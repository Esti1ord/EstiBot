from __future__ import annotations

import asyncio
from datetime import datetime
import json
from pathlib import Path

from scripts import collect_problem_cases as mod


def test_extract_bot_windows_merges_and_splits_dataset_turns():
    rows = [
        {"ts": "2026-12-01T10:00:00", "name": "群友A", "direction": "inbound", "text": f"闲聊 {i}"}
        for i in range(25)
    ]
    rows[3] = {"ts": "2026-12-01T10:03:00", "name": "Esti", "direction": "outbound", "text": "回复1"}
    rows[7] = {"ts": "2026-12-01T10:07:00", "name": "Esti", "direction": "outbound", "text": "回复2"}
    rows[22] = {"ts": "2026-12-01T10:22:00", "name": "Esti", "direction": "outbound", "text": "回复3"}

    windows = mod.extract_bot_windows(rows, before=2, after=2)
    assert len(windows) == 2

    in_ctx, bot_resp, post_react, bot_time = mod.split_window_for_dataset(windows[1])
    assert len(in_ctx) == 2
    assert bot_resp == "回复3"
    assert len(post_react) == 2
    assert bot_time == "2026-12-01 10:22"


def test_run_collect_writes_per_category_jsonl_and_deduplicates(tmp_path: Path, monkeypatch):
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
                        "category": "misunderstood_or_derailed",
                        "severity": "high",
                        "title": "把群梗开香槟当成红酒科普",
                        "diagnosis": "没理解群内黑话，机械百科式回答",
                        "expected_behavior": "识别本群黑话含义，顺着吐槽自然接梗",
                    }
                ]
            }, "mock-fast"
        return {
            "accepted": [
                {
                    "candidate_idx": 0,
                    "category": "misunderstood_or_derailed",
                    "severity": "high",
                    "title": "把群梗开香槟当成红酒科普",
                    "diagnosis": "未命中黑话图谱且触发了百科式语气",
                    "expected_behavior": "识别本群黑话含义，用轻松口吻顺着吐槽接梗，不做百科科普",
                    "suggested_modules": ["estibot/memory_graph.py", "estibot/answer_policy.py"],
                }
            ]
        }, "mock-smart"

    monkeypatch.setattr(mod, "call_llm_json", fake_llm)
    ds_dir = tmp_path / "case-dataset"

    m1 = asyncio.run(mod.run_collect(days=2, groups=[975688631], archive_root=tmp_path / "archives", dataset_dir=ds_dir))
    assert m1["total_cases"] == 1
    assert m1["last_run"]["added_total"] == 1
    assert m1["counts_by_category"]["misunderstood_or_derailed"] == 1

    jsonl_path = ds_dir / "misunderstood_or_derailed.jsonl"
    assert jsonl_path.is_file()
    rec = json.loads(jsonl_path.read_text(encoding="utf-8").splitlines()[0])
    assert rec["input_context"][0]["text"] == "老强怎么又开香槟了"
    assert rec["bot_response"] == "香槟是一种起泡酒，产自法国香槟区。"
    assert rec["post_reactions"][0]["text"] == "？你在科普什么"
    assert rec["status"] == "open"
    assert "estibot/memory_graph.py" in rec["suggested_modules"]

    # Second run on same data must deduplicate via case_id
    m2 = asyncio.run(mod.run_collect(days=2, groups=[975688631], archive_root=tmp_path / "archives", dataset_dir=ds_dir))
    assert m2["total_cases"] == 1
    assert m2["last_run"]["added_total"] == 0
