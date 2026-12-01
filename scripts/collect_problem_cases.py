#!/usr/bin/env python3
"""Periodic collector of real EstiBot group-chat problem cases.

Reads recent daily JSONL chat archives around bot replies, screens them with
unlimited fast models, then synthesizes a prioritized, actionable Markdown
digest with the strongest configured model into ``reports/case-digest/``.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timedelta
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

SCREEN_SYSTEM_PROMPT = """你是 QQ 群聊机器人 EstiBot 的质检分析师。请审阅以下包含机器人（标记为 [Esti]）发言的真实群聊片段，严格筛选出**真正有问题**的典型案例。

重点关注 5 类问题：
1. 答非所问 / 群聊串台 / 没接住群梗或误解上下文
2. 人设出戏 / 语气生硬 / 像客服或说教 / 过度啰嗦
3. 工具链路翻车（联网查错、识图看错、生图偏题、点歌失败、记忆检索翻车或胡编事实）
4. 主动插话时机不当（不该插话硬插、打断正经聊天、或被群友明显吐槽/无视/叫停）
5. 记忆与身份错误（认错群友、混淆大小号/外号、忽略已明确说过的设定）

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "cases": [
    {
      "window_id": 1,
      "time": "YYYY-MM-DD HH:MM",
      "category": "答非所问/串台 | 人设与语气 | 工具与事实翻车 | 主动插话时机 | 记忆与身份错误",
      "severity": "high | medium | low",
      "title": "15字以内概括问题",
      "excerpt": "最关键的 3-6 行精简对话片段（含 [Esti] 的问题发言及前后触发/群友反应）",
      "why_problem": "具体错在哪里（40字内）"
    }
  ]
}

严格规则：
- 正常、自然、有趣的回复绝对不要挑刺；宁缺毋滥，没有明显问题就返回 {"cases": []}。
- 忽略纯测试指令或无关闲聊；重点抓群友表现出困惑、纠正、吐槽或机器人明显逻辑/事实翻车的片段。"""

SYNTHESIS_SYSTEM_PROMPT = """你是 EstiBot 的首席工程复盘顾问。下面是从多个 QQ 群近期聊天中初筛出的候选问题案例。
请你去重、过滤误报、按工程修复价值排序（最多保留 12 条最有价值的典型案例），并为每条指出可能的根因和建议检查的 EstiBot 模块。

常见模块参考：
- 提示词与回复风格：estibot/answer_policy.py, estibot/base_persona.md, estibot/conversation_voice.py
- 上下文与防串台：estibot/context_runtime.py, estibot/transcript_prompt.py, estibot/direct_agent_runtime.py
- 长期记忆与外号/黑话：estibot/memory_graph.py, estibot/memory_distiller.py
- 主动插话与气氛观察：estibot/atmosphere_observer.py
- 联网搜索与抓页：estibot/search/, estibot/page_fetch.py
- 识图与生图：estibot/ocr_runtime.py, estibot/image_generation.py, estibot/draw_context.py
- 语音与点歌：estibot/voice_service.py, estibot/song_cover.py

请只输出严格合法的 JSON 对象（不要 Markdown 代码块）：
{
  "overview": "2-3句话总结本周期整体表现、最高频的共性短板与优先修复方向",
  "cases": [
    {
      "severity": "high | medium | low",
      "category": "分类",
      "group_id": 123456,
      "time": "YYYY-MM-DD HH:MM",
      "title": "简短标题",
      "excerpt": "精简对话片段",
      "diagnosis": "根因分析（具体到上下文/提示词/工具/记忆层面）",
      "suggested_fix": "建议检查的模块与具体改动思路"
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
        k = k.strip()
        v = v.strip()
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
    files: list[Path] = []
    for p in gdir.rglob("*.jsonl"):
        if not p.is_file() or p.name == "shared-recalled.jsonl":
            continue
        if p.stem >= cutoff:
            files.append(p)
    files.sort(key=lambda p: p.relative_to(gdir).as_posix())
    return files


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
    bot_indices = [
        idx for idx, r in enumerate(clean_rows)
        if bool(r.get("is_bot") or r.get("self") or r.get("direction") == "outbound")
    ]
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

    # Cap individual span length to avoid huge blobs
    windows: list[list[dict[str, Any]]] = []
    for lo, hi in spans:
        win = clean_rows[lo:hi]
        if len(win) > 26:
            win = win[:26]
        windows.append(win)

    if len(windows) > max_windows:
        # Prioritize windows with follow-up reactions (longer after-bot activity) & evenly sample
        step = (len(windows) - 1) / float(max_windows - 1)
        windows = [windows[round(i * step)] for i in range(max_windows)]
    return windows


def format_window(win_id: int, rows: list[dict[str, Any]]) -> str:
    lines = [f"=== Window #{win_id} ==="]
    for r in rows:
        raw_ts = r.get("ts") or r.get("timestamp") or ""
        ts_str = (
            datetime.fromtimestamp(raw_ts).strftime("%Y-%m-%d %H:%M")
            if isinstance(raw_ts, (int, float)) and raw_ts > 0
            else str(raw_ts)[:16].replace("T", " ")
        )
        is_bot = bool(r.get("is_bot") or r.get("self") or r.get("direction") == "outbound")
        name = str(r.get("sender_name") or r.get("name") or "群友").strip()[:16]
        tag = "[Esti]" if is_bot else name
        txt = text_utils.redact_secrets(str(r.get("text") or r.get("content") or "").strip())[:220]
        lines.append(f"[{ts_str}] {tag}: {txt}")
    return "\n".join(lines)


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


def render_markdown_report(
    *,
    generated_at: str,
    days: int,
    groups: list[int],
    window_counts: dict[int, int],
    synthesis: dict[str, Any],
    synth_model: str,
    screen_models: set[str],
) -> str:
    cases = synthesis.get("cases") if isinstance(synthesis.get("cases"), list) else []
    overview = str(synthesis.get("overview") or "本周期未发现高优先级明显异常。").strip()
    sev_icon = {"high": "🔴 HIGH", "medium": "🟡 MEDIUM", "low": "🟢 LOW"}

    lines = [
        f"# EstiBot 群聊问题典型案例巡检报告（{generated_at[:10]}）",
        "",
        f"- **巡检范围**：近 `{days}` 天 · 共 `{len(groups)}` 个活跃群 · 扫描 `{sum(window_counts.values())}` 段机器人互动窗口",
        f"- **生成时间**：`{generated_at}`",
        f"- **模型链路**：初筛 `{', '.join(sorted(screen_models)) or 'N/A'}` → 复盘 `{synth_model or 'N/A'}`",
        f"- **各群窗口数**：" + " · ".join(f"`{gid}`({cnt}段)" for gid, cnt in sorted(window_counts.items())),
        "",
        "## 一、周期总览",
        "",
        overview,
        "",
        f"## 二、典型问题案例（共 {len(cases)} 条）",
        "",
    ]
    if not cases:
        lines.append("本周期未筛出明显翻车或需立即修复的典型案例。")
    for idx, c in enumerate(cases, 1):
        if not isinstance(c, dict):
            continue
        sev = sev_icon.get(str(c.get("severity") or "medium").lower(), "🟡 MEDIUM")
        cat = str(c.get("category") or "未分类")
        gid = c.get("group_id") or ""
        tm = str(c.get("time") or "")
        title = str(c.get("title") or f"案例 #{idx}")
        excerpt = text_utils.redact_secrets(str(c.get("excerpt") or "").strip())
        diag = str(c.get("diagnosis") or "").strip()
        fix = str(c.get("suggested_fix") or "").strip()

        lines.extend([
            f"### {idx}. [{sev}] {title}",
            f"- **群号**：`{gid}` ｜ **时间**：`{tm}` ｜ **分类**：`{cat}`",
            "",
            "```text",
            excerpt or "(无对话摘录)",
            "```",
            "",
            f"- **根因分析**：{diag or '待进一步排查'}",
            f"- **建议修改**：{fix or '待人工评估'}",
            "",
        ])
    return "\n".join(lines).rstrip() + "\n"


async def run_digest(*, days: int, groups: list[int], archive_root: Path, out_dir: Path, concurrency: int = 3) -> Path:
    window_counts: dict[int, int] = {}
    batches: list[tuple[int, int, str]] = []  # (group_id, batch_idx, text)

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
        window_counts[gid] = len(windows)
        # Pack up to 6 windows per screening prompt
        for b_idx in range(0, len(windows), 6):
            chunk = windows[b_idx : b_idx + 6]
            formatted = "\n\n".join(format_window(b_idx + i + 1, w) for i, w in enumerate(chunk))
            batches.append((gid, b_idx // 6, formatted))

    sem = asyncio.Semaphore(max(1, concurrency))
    screen_models: set[str] = set()
    raw_candidates: list[dict[str, Any]] = []

    async def _screen(gid: int, text: str) -> list[dict[str, Any]]:
        async with sem:
            parsed, model = await call_llm_json(
                system_prompt=SCREEN_SYSTEM_PROMPT,
                user_prompt=f"群号 {gid} 近期机器人互动记录如下，请筛选真正存在问题的案例：\n\n{text}",
                prefer_smart=False,
                timeout=60.0,
                max_tokens=1800,
            )
            if model:
                screen_models.add(model)
            found: list[dict[str, Any]] = []
            for item in parsed.get("cases") or []:
                if isinstance(item, dict) and item.get("title"):
                    item["group_id"] = gid
                    found.append(item)
            return found

    if batches:
        results = await asyncio.gather(*[_screen(gid, txt) for gid, _, txt in batches])
        for chunk_cases in results:
            raw_candidates.extend(chunk_cases)

    synth_model = ""
    if raw_candidates:
        synth_payload = json.dumps(raw_candidates[:40], ensure_ascii=False)
        synthesis, synth_model = await call_llm_json(
            system_prompt=SYNTHESIS_SYSTEM_PROMPT,
            user_prompt=f"以下是近 {days} 天各群初筛出的 {len(raw_candidates)} 条候选案例，请去重归并并输出最终报告 JSON：\n\n{synth_payload}",
            prefer_smart=True,
            timeout=90.0,
            max_tokens=2800,
        )
        if not synthesis:
            synthesis = {"overview": f"共初筛出 {len(raw_candidates)} 条候选问题（复盘模型未返回，保留初筛结果）。", "cases": raw_candidates[:12]}
    else:
        synthesis = {"overview": f"近 {days} 天共扫描 {sum(window_counts.values())} 段机器人互动窗口，未检出明显异常问题案例。", "cases": []}

    now_str = datetime.now().isoformat(timespec="seconds")
    md = render_markdown_report(
        generated_at=now_str,
        days=days,
        groups=groups,
        window_counts=window_counts,
        synthesis=synthesis,
        synth_model=synth_model,
        screen_models=screen_models,
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{now_str[:10]}.md"
    out_file.write_text(md, encoding="utf-8")
    os.chmod(out_file, 0o600)
    latest = out_dir / "latest.md"
    if latest.is_symlink() or latest.exists():
        latest.unlink()
    latest.symlink_to(out_file.name)

    print(
        f"case_digest_done groups={len(groups)} windows={sum(window_counts.values())} "
        f"candidates={len(raw_candidates)} final_cases={len(synthesis.get('cases') or [])} "
        f"out={out_file}",
        flush=True,
    )
    return out_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect typical EstiBot group-chat problem cases.")
    parser.add_argument("--days", type=int, default=2, help="Number of recent days to scan (default: 2)")
    parser.add_argument("--groups", type=str, default="", help="Optional comma-separated group IDs")
    parser.add_argument("--out-dir", type=str, default=str(REPO_ROOT / "reports" / "case-digest"))
    args = parser.parse_args()

    load_dotenv_file(REPO_ROOT / ".env")
    archive_root = Path(os.getenv("CHAT_ARCHIVE_ROOT", str(REPO_ROOT / "archives")))
    if args.groups.strip():
        groups = [int(x.strip()) for x in args.groups.split(",") if x.strip().isdigit()]
    else:
        groups = discover_active_groups(REPO_ROOT)

    if not groups:
        print("case_digest_skipped reason=no_groups", flush=True)
        return 0

    asyncio.run(run_digest(
        days=max(1, args.days),
        groups=groups,
        archive_root=archive_root,
        out_dir=Path(args.out_dir),
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
