#!/usr/bin/env python3
"""Periodic collector that builds a categorized, eval-ready JSONL dataset of real
EstiBot group-chat problem cases.

Output directory (default: ``reports/case-dataset/``, gitignored, 0600 perms):
  - ``manifest.json``: schema version, counts by category, dedup index, last run metadata
  - ``misunderstood_or_derailed.jsonl``
  - ``persona_or_tone.jsonl``
  - ``tool_or_fact_error.jsonl``
  - ``proactive_timing.jsonl``
  - ``memory_or_identity.jsonl``

Each JSONL line preserves authentic ``input_context``, ``bot_response``, and
``post_reactions`` directly from the archived window alongside LLM-curated
``diagnosis``, ``expected_behavior``, and ``suggested_modules``.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from estibot import model_client, native_chat, text_utils  # noqa: E402

SCHEMA_VERSION = 1

CATEGORIES: dict[str, str] = {
    "misunderstood_or_derailed": "答非所问/串台/没接住梗",
    "persona_or_tone": "人设出戏/语气生硬/客服说教",
    "tool_or_fact_error": "工具链路翻车/事实错误/幻觉",
    "proactive_timing": "主动插话时机不当",
    "memory_or_identity": "记忆与身份错误/认错人或大小号",
}

SCREEN_SYSTEM_PROMPT = """你是 QQ 群聊机器人 EstiBot 的数据集质检筛选员。请审阅以下包含机器人（标记为 [Esti]）发言的真实群聊窗口，严格筛选出**真正存在问题**、值得收录进评测数据集的典型案例。

必须从以下 5 个标准 category 枚举中精确选一：
- misunderstood_or_derailed（答非所问 / 群聊串台 / 没接住群梗或误解上下文）
- persona_or_tone（人设出戏 / 语气生硬 / 像客服或说教 / 过度啰嗦）
- tool_or_fact_error（工具链路翻车：联网查错、识图看错、生图偏题、点歌失败、记忆检索翻车或胡编事实）
- proactive_timing（主动插话时机不当：不该插话硬插、打断正经聊天、或被群友明显吐槽/叫停）
- memory_or_identity（记忆与身份错误：认错群友、混淆大小号/外号、忽略已明确说过的设定）

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "cases": [
    {
      "window_id": 1,
      "category": "misunderstood_or_derailed",
      "severity": "high | medium | low",
      "title": "15字以内概括问题",
      "diagnosis": "具体错在哪里（50字内）",
      "expected_behavior": "理想情况下 Esti 应该怎么回应或处理（60字内，可作评测标准）"
    }
  ]
}

严格规则：
- 正常、自然、有趣的回复绝对不要收录；宁缺毋滥，没有明显问题就返回 {"cases": []}。
- window_id 必须严格对应输入中的 === Window #N === 编号。"""

CURATE_SYSTEM_PROMPT = """你是 EstiBot 评测数据集的终审策展官。下面是从多个群初筛出的候选问题案例。
请你去重、剔除误报与低价值噪音，确认每条案例的精确分类（必须严格属于以下 5 个枚举之一：misunderstood_or_derailed / persona_or_tone / tool_or_fact_error / proactive_timing / memory_or_identity），补全更准确的根因分析（diagnosis）、理想表现评测基准（expected_behavior）以及建议排查模块列表（suggested_modules）。

常见模块参考：
- estibot/answer_policy.py, estibot/base_persona.md, estibot/conversation_voice.py
- estibot/context_runtime.py, estibot/transcript_prompt.py, estibot/direct_agent_runtime.py
- estibot/memory_graph.py, estibot/memory_distiller.py
- estibot/atmosphere_observer.py
- estibot/search/, estibot/page_fetch.py
- estibot/ocr_runtime.py, estibot/image_generation.py, estibot/draw_context.py
- estibot/voice_service.py, estibot/song_cover.py

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "accepted": [
    {
      "candidate_idx": 0,
      "category": "misunderstood_or_derailed",
      "severity": "high | medium | low",
      "title": "简短标题",
      "diagnosis": "根因分析（具体到上下文/提示词/工具/记忆层面）",
      "expected_behavior": "作为自动化评测/人工验收标准的理想回复行为",
      "suggested_modules": ["estibot/answer_policy.py"]
    }
  ]
}"""


def load_dotenv_file(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in {"'", '"'}:
            v = v[1:-1]
        if k and k not in os.environ:
            os.environ[k] = v


def extract_json_object(raw: str) -> dict[str, Any]:
    text = str(raw or "").strip()
    if not text:
        return {}
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        text = fenced.group(1).strip()
    s, e = text.find("{"), text.rfind("}")
    if s >= 0 and e > s:
        text = text[s : e + 1]
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        return {}


def discover_active_groups(repo_root: Path) -> list[int]:
    ids: set[int] = set()
    for env_key in ("TARGET_GROUP_ID", "GROUP_IDS"):
        for part in re.split(r"[\s,]+", os.getenv(env_key, "")):
            if part.strip().isdigit():
                ids.add(int(part.strip()))
    list_file = Path(os.getenv("GROUP_LIST_FILE", str(repo_root / "groups" / "groups.txt")))
    if list_file.is_file():
        for line in list_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.split("#", 1)[0].strip()
            if line.isdigit():
                ids.add(int(line))
    return sorted(ids)


def list_recent_archive_files(archive_root: Path, group_id: int, *, days: int) -> list[Path]:
    gdir = archive_root / str(group_id)
    if not gdir.is_dir():
        return []
    cutoff = (datetime.now() - timedelta(days=max(1, days))).strftime("%Y-%m-%d")
    files = [
        p for p in gdir.rglob("*.jsonl")
        if p.is_file() and p.name != "shared-recalled.jsonl" and p.stem >= cutoff
    ]
    files.sort(key=lambda p: p.relative_to(gdir).as_posix())
    return files


def _is_bot_row(r: dict[str, Any]) -> bool:
    return bool(r.get("is_bot") or r.get("self") or r.get("direction") == "outbound")


def _format_ts(raw_ts: Any) -> str:
    if isinstance(raw_ts, (int, float)) and raw_ts > 0:
        return datetime.fromtimestamp(raw_ts).strftime("%Y-%m-%d %H:%M")
    return str(raw_ts or "")[:16].replace("T", " ")


def _normalize_turn(r: dict[str, Any]) -> dict[str, str]:
    is_bot = _is_bot_row(r)
    speaker = "Esti" if is_bot else str(r.get("sender_name") or r.get("name") or "群友").strip()[:20]
    txt = text_utils.redact_secrets(str(r.get("text") or r.get("content") or "").strip())[:500]
    return {
        "role": "assistant" if is_bot else "user",
        "speaker": speaker,
        "time": _format_ts(r.get("ts") or r.get("timestamp")),
        "text": txt,
    }


def extract_bot_windows(
    rows: list[dict[str, Any]],
    *,
    before: int = 8,
    after: int = 6,
    max_windows: int = 24,
) -> list[list[dict[str, Any]]]:
    """Extract merged conversation windows surrounding Esti outbound messages."""
    clean_rows = [
        r for r in rows
        if isinstance(r, dict)
        and str(r.get("text") or r.get("content") or "").strip() not in {"", "（非文本消息）"}
    ]
    bot_indices = [idx for idx, r in enumerate(clean_rows) if _is_bot_row(r)]
    if not bot_indices:
        return []

    spans: list[list[int]] = []
    for idx in bot_indices:
        lo = max(0, idx - before)
        hi = min(len(clean_rows), idx + after + 1)
        if spans and lo <= spans[-1][1] + 2:
            spans[-1][1] = max(spans[-1][1], hi)
        else:
            spans.append([lo, hi])

    windows = [clean_rows[lo:hi][:26] for lo, hi in spans]
    if len(windows) > max_windows:
        step = (len(windows) - 1) / float(max_windows - 1)
        windows = [windows[round(i * step)] for i in range(max_windows)]
    return windows


def split_window_for_dataset(rows: list[dict[str, Any]]) -> tuple[list[dict[str, str]], str, list[dict[str, str]], str]:
    """Split a raw archive window into (input_context, bot_response, post_reactions, bot_time)."""
    turns = [_normalize_turn(r) for r in rows]
    bot_positions = [i for i, t in enumerate(turns) if t["role"] == "assistant"]
    if not bot_positions:
        return turns, "", [], turns[-1]["time"] if turns else ""
    first_bot = bot_positions[0]
    last_bot = bot_positions[-1]
    input_ctx = turns[:first_bot]
    bot_replies = [turns[i]["text"] for i in bot_positions]
    bot_response = "\n".join(bot_replies)
    post_reactions = turns[last_bot + 1 :]
    bot_time = turns[first_bot]["time"]
    return input_ctx, bot_response, post_reactions, bot_time


def format_window(win_id: int, rows: list[dict[str, Any]]) -> str:
    lines = [f"=== Window #{win_id} ==="]
    for r in rows:
        t = _normalize_turn(r)
        tag = "[Esti]" if t["role"] == "assistant" else t["speaker"]
        lines.append(f"[{t['time']}] {tag}: {t['text'][:240]}")
    return "\n".join(lines)


def make_case_id(group_id: int, bot_time: str, bot_response: str) -> str:
    sig = f"{group_id}|{bot_time[:16]}|{bot_response[:80]}"
    return hashlib.sha1(sig.encode("utf-8")).hexdigest()[:12]


def _model_routes(*, prefer_smart: bool) -> list[tuple[str, str, str]]:
    primary = (
        os.getenv("PRIMARY_MODEL_BASE_URL", "").strip(),
        os.getenv("PRIMARY_MODEL_API_KEY_ENV", "").strip(),
        os.getenv("PRIMARY_MODEL", "").strip(),
    )
    vice = (
        os.getenv("VICE_MODEL_BASE_URL", "").strip(),
        os.getenv("VICE_MODEL_API_KEY_ENV", "").strip(),
        os.getenv("VICE_MODEL", "").strip(),
    )
    second = (
        os.getenv("SECOND_FALLBACK_MODEL_BASE_URL", "").strip(),
        os.getenv("SECOND_FALLBACK_MODEL_API_KEY_ENV", "").strip(),
        os.getenv("SECOND_FALLBACK_MODEL", "").strip(),
    )
    order = [vice, primary, second] if prefer_smart else [second, primary, vice]
    out: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for base_url, key_env, model in order:
        if not base_url or not key_env or not model or not os.getenv(key_env, "").strip():
            continue
        if (base_url, model) not in seen:
            seen.add((base_url, model))
            out.append((base_url, key_env, model))
    return out


async def call_llm_json(
    *,
    system_prompt: str,
    user_prompt: str,
    prefer_smart: bool,
    timeout: float,
    max_tokens: int,
) -> tuple[dict[str, Any], str]:
    for base_url, key_env, model in _model_routes(prefer_smart=prefer_smart):
        cfg = model_client.OpenAICompatibleTextConfig(
            base_url=base_url,
            api_key_env=key_env,
            model=model,
            timeout=timeout,
            max_output_tokens=max_tokens,
            reasoning_effort="high" if prefer_smart else "low",
            usage_purpose="context_summary",
            usage_phase="fallback" if prefer_smart else "primary",
            json_output=True,
        )
        try:
            turn = await native_chat.complete(
                [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                [],
                config=cfg,
                allow_tools=False,
                json_output=True,
            )
            msg = getattr(turn, "message", None)
            raw = (msg.get("content") if isinstance(msg, dict) else "") or ""
            if turn.ok and raw.strip():
                parsed = extract_json_object(raw)
                if parsed:
                    return parsed, model
        except Exception:
            continue
    return {}, ""


def _load_existing_case_ids(dataset_dir: Path) -> set[str]:
    seen: set[str] = set()
    for cat in CATEGORIES:
        fp = dataset_dir / f"{cat}.jsonl"
        if not fp.is_file():
            continue
        for line in fp.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                cid = str(obj.get("case_id") or "").strip()
                if cid:
                    seen.add(cid)
            except Exception:
                continue
    return seen


def write_dataset_records(dataset_dir: Path, records: list[dict[str, Any]], *, meta: dict[str, Any]) -> dict[str, Any]:
    """Append deduplicated records into per-category JSONL files and refresh ``manifest.json``."""
    dataset_dir.mkdir(parents=True, exist_ok=True)
    existing_ids = _load_existing_case_ids(dataset_dir)
    added_by_cat: dict[str, int] = {cat: 0 for cat in CATEGORIES}
    total_added = 0

    for rec in records:
        cat = str(rec.get("category") or "").strip()
        if cat not in CATEGORIES:
            cat = "misunderstood_or_derailed"
            rec["category"] = cat
            rec["category_zh"] = CATEGORIES[cat]
        cid = str(rec.get("case_id") or "").strip()
        if not cid or cid in existing_ids:
            continue
        existing_ids.add(cid)
        fp = dataset_dir / f"{cat}.jsonl"
        with fp.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        os.chmod(fp, 0o600)
        added_by_cat[cat] += 1
        total_added += 1

    # Recompute exact totals across all category files for manifest.json
    counts_by_cat: dict[str, int] = {}
    total_cases = 0
    for cat in CATEGORIES:
        fp = dataset_dir / f"{cat}.jsonl"
        cnt = sum(1 for ln in fp.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()) if fp.is_file() else 0
        counts_by_cat[cat] = cnt
        total_cases += cnt

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "format": "per-category-jsonl",
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "categories": CATEGORIES,
        "total_cases": total_cases,
        "counts_by_category": counts_by_cat,
        "last_run": {**meta, "added_total": total_added, "added_by_category": added_by_cat},
    }
    manifest_path = dataset_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(manifest_path, 0o600)
    return manifest


async def run_collect(*, days: int, groups: list[int], archive_root: Path, dataset_dir: Path, concurrency: int = 3) -> dict[str, Any]:
    window_lookup: dict[tuple[int, int], list[dict[str, Any]]] = {}
    batches: list[tuple[int, str]] = []
    total_windows = 0

    for gid in groups:
        rows: list[dict[str, Any]] = []
        for fp in list_recent_archive_files(archive_root, gid, days=days):
            for line in fp.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        rows.append(obj)
                except Exception:
                    continue
        windows = extract_bot_windows(rows)
        total_windows += len(windows)
        for idx, win in enumerate(windows, 1):
            window_lookup[(gid, idx)] = win
        for b_idx in range(0, len(windows), 6):
            chunk = windows[b_idx : b_idx + 6]
            formatted = "\n\n".join(format_window(b_idx + i + 1, w) for i, w in enumerate(chunk))
            batches.append((gid, formatted))

    sem = asyncio.Semaphore(max(1, concurrency))
    screen_models: set[str] = set()
    candidates: list[dict[str, Any]] = []

    async def _screen(gid: int, text: str) -> list[dict[str, Any]]:
        async with sem:
            parsed, model = await call_llm_json(
                system_prompt=SCREEN_SYSTEM_PROMPT,
                user_prompt=f"群号 {gid} 近期机器人互动窗口如下，请严格筛选值得收录进评测数据集的问题案例：\n\n{text}",
                prefer_smart=False,
                timeout=60.0,
                max_tokens=1800,
            )
            if model:
                screen_models.add(model)
            found: list[dict[str, Any]] = []
            for item in parsed.get("cases") or []:
                if not isinstance(item, dict) or not item.get("title"):
                    continue
                try:
                    wid = int(item.get("window_id") or 0)
                except (TypeError, ValueError):
                    wid = 0
                raw_win = window_lookup.get((gid, wid))
                if not raw_win:
                    continue
                in_ctx, bot_resp, post_react, bot_time = split_window_for_dataset(raw_win)
                if not bot_resp:
                    continue
                found.append({
                    "group_id": gid,
                    "window_id": wid,
                    "time": bot_time,
                    "category": str(item.get("category") or "misunderstood_or_derailed").strip(),
                    "severity": str(item.get("severity") or "medium").strip().lower(),
                    "title": str(item.get("title") or "").strip()[:60],
                    "diagnosis": str(item.get("diagnosis") or "").strip()[:240],
                    "expected_behavior": str(item.get("expected_behavior") or "").strip()[:240],
                    "input_context": in_ctx,
                    "bot_response": bot_resp,
                    "post_reactions": post_react,
                })
            return found

    if batches:
        results = await asyncio.gather(*[_screen(gid, txt) for gid, txt in batches])
        for chunk_cases in results:
            candidates.extend(chunk_cases)

    curated_records: list[dict[str, Any]] = []
    curate_model = ""
    now_str = datetime.now().isoformat(timespec="seconds")

    if candidates:
        compact = [
            {
                "candidate_idx": idx,
                "group_id": c["group_id"],
                "time": c["time"],
                "category": c["category"],
                "severity": c["severity"],
                "title": c["title"],
                "input_tail": [f"{t['speaker']}: {t['text'][:120]}" for t in c["input_context"][-4:]],
                "bot_response": c["bot_response"][:240],
                "post_reactions": [f"{t['speaker']}: {t['text'][:120]}" for t in c["post_reactions"][:4]],
                "diagnosis": c["diagnosis"],
                "expected_behavior": c["expected_behavior"],
            }
            for idx, c in enumerate(candidates[:40])
        ]
        curated, curate_model = await call_llm_json(
            system_prompt=CURATE_SYSTEM_PROMPT,
            user_prompt=f"以下是近 {days} 天初筛出的 {len(compact)} 条候选问题案例，请终审去重并输出 accepted 列表 JSON：\n\n"
            + json.dumps(compact, ensure_ascii=False),
            prefer_smart=True,
            timeout=90.0,
            max_tokens=2800,
        )
        accepted = curated.get("accepted") if isinstance(curated.get("accepted"), list) else []
        if not accepted:
            # Fallback to screened candidates if curation model returned empty
            accepted = [
                {
                    "candidate_idx": i,
                    "category": c["category"],
                    "severity": c["severity"],
                    "title": c["title"],
                    "diagnosis": c["diagnosis"],
                    "expected_behavior": c["expected_behavior"],
                    "suggested_modules": [],
                }
                for i, c in enumerate(candidates[:15])
            ]
        for acc in accepted:
            if not isinstance(acc, dict):
                continue
            try:
                c_idx = int(acc.get("candidate_idx"))
            except (TypeError, ValueError):
                continue
            if not 0 <= c_idx < len(candidates):
                continue
            base = candidates[c_idx]
            cat = str(acc.get("category") or base["category"]).strip()
            if cat not in CATEGORIES:
                cat = "misunderstood_or_derailed"
            sev = str(acc.get("severity") or base["severity"]).strip().lower()
            if sev not in {"high", "medium", "low"}:
                sev = "medium"
            mods = [str(m).strip() for m in (acc.get("suggested_modules") or []) if str(m).strip()][:5]
            curated_records.append({
                "case_id": make_case_id(base["group_id"], base["time"], base["bot_response"]),
                "collected_at": now_str,
                "group_id": base["group_id"],
                "time": base["time"],
                "category": cat,
                "category_zh": CATEGORIES[cat],
                "severity": sev,
                "title": str(acc.get("title") or base["title"]).strip()[:60],
                "input_context": base["input_context"],
                "bot_response": base["bot_response"],
                "post_reactions": base["post_reactions"],
                "diagnosis": str(acc.get("diagnosis") or base["diagnosis"]).strip()[:320],
                "expected_behavior": str(acc.get("expected_behavior") or base["expected_behavior"]).strip()[:320],
                "suggested_modules": mods,
                "status": "open",
                "source_model": curate_model or (sorted(screen_models)[0] if screen_models else ""),
            })

    manifest = write_dataset_records(
        dataset_dir,
        curated_records,
        meta={
            "days": days,
            "groups_scanned": len(groups),
            "windows_scanned": total_windows,
            "candidates_screened": len(candidates),
            "screen_models": sorted(screen_models),
            "curate_model": curate_model,
        },
    )
    print(
        f"case_dataset_done groups={len(groups)} windows={total_windows} "
        f"candidates={len(candidates)} added={manifest['last_run']['added_total']} "
        f"total={manifest['total_cases']} dir={dataset_dir}",
        flush=True,
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect categorized EstiBot problem-case dataset (JSONL).")
    parser.add_argument("--days", type=int, default=2, help="Number of recent days to scan (default: 2)")
    parser.add_argument("--groups", type=str, default="", help="Optional comma-separated group IDs")
    parser.add_argument("--out-dir", type=str, default=str(REPO_ROOT / "reports" / "case-dataset"))
    args = parser.parse_args()

    load_dotenv_file(REPO_ROOT / ".env")
    archive_root = Path(os.getenv("CHAT_ARCHIVE_ROOT", str(REPO_ROOT / "archives")))
    if args.groups.strip():
        groups = [int(x.strip()) for x in args.groups.split(",") if x.strip().isdigit()]
    else:
        groups = discover_active_groups(REPO_ROOT)

    if not groups:
        print("case_dataset_skipped reason=no_groups", flush=True)
        return 0

    asyncio.run(run_collect(
        days=max(1, args.days),
        groups=groups,
        archive_root=archive_root,
        dataset_dir=Path(args.out_dir),
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
