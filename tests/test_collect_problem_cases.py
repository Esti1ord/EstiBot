from __future__ import annotations

import asyncio
from datetime import datetime
import json
from pathlib import Path

from scripts import collect_problem_cases as mod


def test_extract_bot_windows_merges_and_isolates():
    rows = [
        {"ts": "2026-12-01T10:00:00", "name": "群友A", "direction": "inbound", "text": f"闲聊 {i}"}
        for i in range(25)
    ]
    # Add two nearby bot replies (should merge into 1 window) and one far bot reply (2nd window)
    rows[3] = {"ts": "2026-12-01T10:03:00", "name": "Esti", "direction": "outbound", "text": "回复1"}
    rows[7] = {"ts": "2026-12-01T10:07:00", "name": "Esti", "direction": "outbound", "text": "回复2"}
    rows[22] = {"ts": "2026-12-01T10:22:00", "name": "Esti", "direction": "outbound", "text": "回复3"}

    windows = mod.extract_bot_windows(rows, before=2, after=2)
    assert len(windows) == 2
    assert any(r["text"] == "回复1" for r in windows[0])
    assert any(r["text"] == "回复2" for r in windows[0])
    assert any(r["text"] == "回复3" for r in windows[1])


def test_run_digest_end_to_end_with_mock_llm(tmp_path: Path, monkeypatch):
    today = datetime.now().strftime("%Y-%m-%d")
    month = today[:7]
    gdir = tmp_path / "archives" / "975688631" / month
    gdir.mkdir(parents=True)
    rows = [
        {"ts": f"{today}T12:00:00", "name": "群友A", "direction": "inbound", "text": "老强怎么又开香槟了"},
        {"ts": f"{today}T12:00:05", "name": "Esti", "direction": "outbound", "text": "香槟是一种起泡酒，产自法国香槟区。"},
        {"ts": f"{today}T12:00:12", "name": "群友A", "direction": "inbound", "text": "？你在科普什么"},
    ]
    (gdir / f"{today}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")

    async def fake_llm(*, system_prompt, user_prompt, prefer_smart, timeout, max_tokens):
        if not prefer_smart:
            return {
                "cases": [
                    {
                        "window_id": 1,
                        "time": f"{today} 12:00",
                        "category": "答非所问/串台",
                        "severity": "high",
                        "title": "把群梗开香槟当成红酒科普",
                        "excerpt": "群友A: 老强怎么又开香槟了\n[Esti]: 香槟是一种起泡酒...\n群友A: ？你在科普什么",
                        "why_problem": "没理解群内黑话，机械百科式回答",
                    }
                ]
            }, "mock-fast"
        return {
            "overview": "本周期发现 1 例典型的群梗字面化科普翻车。",
            "cases": [
                {
                    "severity": "high",
                    "category": "答非所问/串台",
                    "group_id": 975688631,
                    "time": f"{today} 12:00",
                    "title": "把群梗开香槟当成红酒科普",
                    "excerpt": "群友A: 老强怎么又开香槟了\n[Esti]: 香槟是一种起泡酒...",
                    "diagnosis": "未命中黑话图谱且触发了百科式语气",
                    "suggested_fix": "检查 estibot/memory_graph.py 黑话注入与 estibot/answer_policy.py",
                }
            ],
        }, "mock-smart"

    monkeypatch.setattr(mod, "call_llm_json", fake_llm)
    out_dir = tmp_path / "reports"
    out_file = asyncio.run(mod.run_digest(days=2, groups=[975688631], archive_root=tmp_path / "archives", out_dir=out_dir))
    assert out_file.is_file()
    assert (out_dir / "latest.md").is_symlink()
    text = out_file.read_text(encoding="utf-8")
    assert "把群梗开香槟当成红酒科普" in text
    assert "estibot/memory_graph.py" in text
