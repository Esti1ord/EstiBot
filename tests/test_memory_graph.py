from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from starlette.requests import Request

import bridge
from estibot import admin_routes, memory_distiller, memory_graph, native_chat


def _make_request(client_host: str = "127.0.0.1") -> Request:
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/admin/controls/graph",
        "headers": [],
        "client": (client_host, 12345),
    }
    return Request(scope)


def test_memory_graph_store_alt_accounts_merge_supersede_and_recall(tmp_path: Path):
    store = memory_graph.MemoryGraphStore(tmp_path, 975688631)

    # 1. Upsert person with main QQ and nickname
    p1 = store.upsert_entity(
        kind="person",
        canonical_name="阿强",
        summary="主玩音游，常驻夜猫子",
        aliases=[("qq:1110001", "qq_id"), ("老强", "nickname")],
        confidence=0.88,
        status="confirmed",
    )
    # Upsert alt account as separate entity initially
    p2 = store.upsert_entity(
        kind="person",
        canonical_name="小强小号",
        summary="阿强的备用号",
        aliases=[("qq:2220002", "qq_id")],
        confidence=0.80,
        status="confirmed",
    )
    store.add_claim(
        subject_id=p2,
        predicate="alt_account",
        object_text="2220002 是阿强的深夜水群小号",
        confidence=0.85,
        status="confirmed",
    )

    # 2. Merge alt account into main person
    assert store.merge_entities(p1, p2) is True
    exported = store.export_graph()
    assert len(exported["entities"]) == 1
    merged = exported["entities"][0]
    assert merged["id"] == p1
    alias_values = {a["alias"] for a in merged["aliases"]}
    assert "qq:1110001" in alias_values
    assert "qq:2220002" in alias_values
    assert "老强" in alias_values
    assert any("深夜水群小号" in c["text"] for c in merged["claims"])

    # 3. Claim superseding
    c_old = store.add_claim(
        subject_id=p1,
        predicate="preference",
        object_text="最爱喝无糖可乐",
        confidence=0.8,
        status="confirmed",
    )
    c_new = store.add_claim(
        subject_id=p1,
        predicate="preference",
        object_text="最近戒可乐了，改喝东方树叶",
        supersedes_text="无糖可乐",
        confidence=0.9,
        status="confirmed",
    )
    assert c_old != c_new
    active_claims = store.export_graph()["entities"][0]["claims"]
    assert all("无糖可乐" not in c["text"] for c in active_claims)
    assert any("东方树叶" in c["text"] for c in active_claims)

    # 4. Locked entity protection
    assert store.update_entity(p1, status="locked") is True
    store.upsert_entity(
        kind="person",
        canonical_name="阿强被覆盖",
        summary="不应该覆盖已锁定简介",
        aliases=[("qq:1110001", "qq_id")],
        confidence=0.99,
        status="confirmed",
    )
    after_lock = store.export_graph()["entities"][0]
    assert after_lock["status"] == "locked"
    assert after_lock["canonical_name"] == "阿强"
    assert after_lock["summary"] == "主玩音游，常驻夜猫子"

    # 5. Slang & episodes + deterministic prompt injection + hybrid recall
    store.upsert_entity(
        kind="slang",
        canonical_name="开香槟",
        summary="指还没赢就提前庆祝结果翻车",
        aliases=[("提前开香槟", "nickname")],
        confidence=0.9,
        status="confirmed",
    )
    store.add_episode(
        title="深夜翻车开香槟",
        summary="阿强用小号打排位赛提前开香槟结果被翻盘",
        keywords=["开香槟", "排位", "阿强"],
        entity_ids=[p1],
    )

    prompt_ctx = store.render_prompt_context(
        user_text="老强怎么又在提前开香槟了",
        sender_qq="2220002",
    )
    assert "阿强" in prompt_ctx
    assert "开香槟" in prompt_ctx
    assert "东方树叶" in prompt_ctx

    recall_res = store.hybrid_recall("老强 翻车")
    assert recall_res["entities"]
    assert recall_res["entities"][0]["name"] == "阿强"
    assert recall_res["episodes"]
    assert "深夜翻车开香槟" in recall_res["episodes"][0]["title"]

    # Recall directly by alt-account QQ number
    qq_recall = store.hybrid_recall("2220002 是谁的小号")
    assert qq_recall["entities"]
    assert qq_recall["entities"][0]["name"] == "阿强"

    # Same-day semantic duplicate episode is deduplicated
    ep_before = len(store.export_graph()["episodes"])
    store.add_episode(
        title="阿强深夜打排位开香槟翻车",
        summary="阿强用小号打排位赛提前开香槟结果被翻盘",
        keywords=["开香槟", "排位", "阿强"],
        entity_ids=[p1],
    )
    assert len(store.export_graph()["episodes"]) == ep_before

    # 6. Strict per-group isolation
    other_store = memory_graph.MemoryGraphStore(tmp_path, 425744312)
    assert other_store.export_graph()["entities"] == []


def test_memory_distiller_incremental_and_nightly(tmp_path: Path, monkeypatch):
    group_id = 975688631
    arch_dir = tmp_path / "archives" / str(group_id)
    arch_dir.mkdir(parents=True)
    lines = [
        json.dumps({"ts": 1700000000 + i, "user_id": "10086", "sender_name": "小李", "text": f"大家叫我李哥就行，我小号是 20086，今天又爆金币了 第{i}条"})
        for i in range(5)
    ]
    (arch_dir / "2026-12-01.jsonl").write_text("\n".join(lines), encoding="utf-8")

    # Reset module cooldown state
    memory_distiller._LAST_RUN_AT.clear()
    memory_distiller._PENDING_COUNTS.clear()

    calls = []

    async def fake_complete(messages, tools, *, config, allow_tools=False, json_output=False):
        calls.append((config.model, config.reasoning_effort))
        if len(calls) == 1:
            payload = {
                "people": [
                    {
                        "canonical_name": "小李",
                        "qq_ids": ["10086", "20086"],
                        "aliases": ["李哥"],
                        "summary": "群里常驻老哥",
                        "confidence": 0.88,
                    },
                    {
                        "canonical_name": "李哥小号",
                        "qq_ids": ["30086"],
                        "aliases": [],
                        "summary": "疑似小李的另一个号",
                        "confidence": 0.65,
                    },
                ],
                "slang": [
                    {
                        "term": "爆金币",
                        "aliases": ["爆米"],
                        "meaning": "指花钱买单或抽卡氪金",
                        "confidence": 0.9,
                    }
                ],
                "claims": [
                    {
                        "subject": "小李",
                        "predicate": "alt_account",
                        "object": "20086 是小李的常用小号",
                        "supersedes": "",
                        "confidence": 0.85,
                    }
                ],
                "episodes": [
                    {
                        "title": "小李自爆大小号",
                        "summary": "小李在群里公开了自己的小号 20086 并调侃爆金币",
                        "keywords": ["小李", "20086", "爆金币"],
                        "participants": ["小李"],
                    }
                ],
            }
            return native_chat.Turn(ok=True, message={"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)})
        else:
            # Nightly review merges 李哥小号 into 小李
            store = memory_graph.MemoryGraphStore(tmp_path / "groups", group_id)
            ents = store.export_graph()["entities"]
            keep = next(e["id"] for e in ents if e["canonical_name"] == "小李")
            drop = next(e["id"] for e in ents if e["canonical_name"] == "李哥小号")
            payload = {
                "merge_entities": [{"keep_id": keep, "drop_id": drop, "reason": "同一个人的大小号"}],
                "update_entities": [{"id": keep, "summary": "群里常驻老哥，拥有多个小号", "status": "confirmed", "add_aliases": ["老李"]}],
                "supersede_claims": [],
                "add_claims": [{"subject_id": keep, "predicate": "identity", "object": "已确认 10086/20086/30086 均为小李", "confidence": 0.92}],
                "review_note": "合并了小李的重复小号实体并补全别名",
            }
            return native_chat.Turn(ok=True, message={"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)})

    rt = SimpleNamespace(
        GROUP_CONFIG_DIR=tmp_path / "groups",
        CHAT_ARCHIVE_CONFIG=SimpleNamespace(root=tmp_path / "archives"),
        recent_messages_for_group=lambda gid: [],
        context_store=SimpleNamespace(is_pending_bot_context_item=lambda x: False),
        primary_text_http_config_for_group=lambda gid: {"base_url": "http://mock", "api_key_env": "K", "model": "fast-model"},
        fallback_text_http_config=lambda: {"base_url": "http://mock", "api_key_env": "K", "model": "smart-model"},
        model_client=SimpleNamespace(OpenAICompatibleTextConfig=lambda **kw: SimpleNamespace(**kw)),
        native_chat=SimpleNamespace(complete=fake_complete),
    )

    inc = asyncio.run(memory_distiller.distill_incremental(rt, group_id, force=True))
    assert inc["ok"] is True
    assert inc["model"] == "fast-model"
    assert inc["people"] == 2
    assert inc["slang"] == 1
    assert inc["episodes"] == 1

    # Second incremental run with no new messages should skip via cursor
    inc2 = asyncio.run(memory_distiller.distill_incremental(rt, group_id, force=True))
    assert inc2["ok"] is True
    assert inc2["skipped"] == "no_new_messages"

    nightly = asyncio.run(memory_distiller.run_nightly_review(rt, group_id=group_id))
    assert nightly["ok"] is True
    res0 = nightly["results"][0]
    assert res0["model"] == "smart-model"
    assert res0["merged"] == 1
    assert res0["updated"] == 1
    assert res0["added"] == 1

    store = memory_graph.MemoryGraphStore(tmp_path / "groups", group_id)
    final_ents = store.export_graph()["entities"]
    # 2 people merged into 1 + 1 slang = 2 entities total
    assert len(final_ents) == 2
    xiaoli = next(e for e in final_ents if e["canonical_name"] == "小李")
    assert any(a["alias"] == "老李" and a["source"] == "nightly" for a in xiaoli["aliases"])
    assert any(a["alias"] == "qq:30086" for a in xiaoli["aliases"])


def test_admin_graph_routes_local_and_remote_guard(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(bridge, "GROUP_CONFIG_DIR", tmp_path)
    local_req = _make_request("127.0.0.1")
    remote_req = _make_request("203.0.113.9")

    # Remote rejected
    with pytest.raises(Exception) as exc:
        asyncio.run(admin_routes.admin_graph_get(bridge, remote_req, group_id=975688631))
    assert getattr(exc.value, "status_code", None) == 403

    # Upsert 2 entities via admin route
    r1 = asyncio.run(
        admin_routes.admin_graph_entity_action(
            bridge,
            local_req,
            admin_routes.AdminGraphEntityRequest(
                group_id=975688631,
                action="upsert",
                kind="person",
                canonical_name="测试大号",
                summary="管理员手动录入",
                alias="大号哥, qq:555111",
                alias_kind="nickname",
            ),
        )
    )
    assert r1["ok"] is True
    e1 = r1["entity_id"]

    r2 = asyncio.run(
        admin_routes.admin_graph_entity_action(
            bridge,
            local_req,
            admin_routes.AdminGraphEntityRequest(
                group_id=975688631,
                action="upsert",
                kind="person",
                canonical_name="测试小号",
                alias="qq:555222",
                alias_kind="qq_id",
            ),
        )
    )
    e2 = r2["entity_id"]

    # Merge via admin route
    merged = asyncio.run(
        admin_routes.admin_graph_merge(
            bridge,
            local_req,
            admin_routes.AdminGraphMergeRequest(group_id=975688631, keep_id=e1, drop_id=e2),
        )
    )
    assert merged["ok"] is True

    # Inspect graph
    snap = asyncio.run(admin_routes.admin_graph_get(bridge, local_req, group_id=975688631))
    assert snap["ok"] is True
    assert len(snap["entities"]) == 1
    assert snap["entities"][0]["status"] == "locked"
    assert any(a["alias"] == "qq:555222" for a in snap["entities"][0]["aliases"])


def test_backfill_history_nested_archives_and_style_profile(tmp_path: Path):
    group_id = 975688631
    # Create realistic nested YYYY-MM/YYYY-MM-DD.jsonl layout + shared-recalled.jsonl (must be ignored)
    month_dir = tmp_path / "archives" / str(group_id) / "2026-11"
    month_dir.mkdir(parents=True)
    (tmp_path / "archives" / str(group_id) / "shared-recalled.jsonl").write_text(
        json.dumps({"ts": 1700000000, "user_id": "999", "sender_name": "撤回", "text": "不应读取"}) + "\n",
        encoding="utf-8",
    )
    for day in ("2026-11-28", "2026-11-29"):
        rows = [
            json.dumps({
                "ts": 1700000000 + i * 10,
                "user_id": "88001",
                "sender_name": "老王",
                "text": f"今天群里又在刷{day}的老梗了，大家短句吐槽节奏真快 第{i}条",
            })
            for i in range(15)
        ]
        (month_dir / f"{day}.jsonl").write_text("\n".join(rows), encoding="utf-8")

    async def fake_complete(messages, tools, *, config, allow_tools=False, json_output=False):
        sys_p = messages[0]["content"]
        if "发言风格分析师" in sys_p:
            payload = {
                "tone": "轻松吐槽、二次元玩梗",
                "rhythm": "短句高频接梗",
                "banter_habits": "喜欢用反问和接龙玩梗",
                "boundaries": "不人身攻击不刷屏",
                "summary_block": "本群氛围轻松爱吐槽，偏好短句接梗与自然互动，保持自己性格即可。",
            }
        elif "深度复盘整理官" in sys_p:
            payload = {
                "merge_entities": [],
                "update_entities": [],
                "supersede_claims": [],
                "add_claims": [],
                "review_note": "已完成历史回溯复盘",
            }
        else:
            payload = {
                "people": [{"canonical_name": "老王", "qq_ids": ["88001"], "aliases": ["王哥"], "summary": "群里活跃老哥", "confidence": 0.9}],
                "slang": [{"term": "老梗接龙", "aliases": [], "meaning": "群友集体接梗吐槽", "confidence": 0.86}],
                "claims": [],
                "episodes": [{"title": "群友刷老梗接龙", "summary": "老王带头在群里接梗吐槽", "keywords": ["老王", "老梗"], "participants": ["老王"]}],
            }
        return native_chat.Turn(ok=True, message={"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)})

    rt = SimpleNamespace(
        GROUP_CONFIG_DIR=tmp_path / "groups",
        CHAT_ARCHIVE_CONFIG=SimpleNamespace(root=tmp_path / "archives"),
        recent_messages_for_group=lambda gid: [],
        context_store=SimpleNamespace(is_pending_bot_context_item=lambda x: False),
        primary_text_http_config_for_group=lambda gid: {"base_url": "http://mock", "api_key_env": "K", "model": "fast-model"},
        fallback_text_http_config=lambda: {"base_url": "http://mock", "api_key_env": "K", "model": "smart-model"},
        model_client=SimpleNamespace(OpenAICompatibleTextConfig=lambda **kw: SimpleNamespace(**kw)),
        native_chat=SimpleNamespace(complete=fake_complete),
    )

    files = memory_distiller._list_daily_archive_files(rt, group_id)
    assert [f.name for f in files] == ["2026-11-28.jsonl", "2026-11-29.jsonl"]

    res = asyncio.run(memory_distiller.backfill_history(rt, group_id, days=30, max_chunks=4, chunk_size=15, concurrency=2))
    assert res["ok"] is True
    assert res["chunks_ok"] >= 1
    assert res["style_ok"] is True
    assert res["review_ok"] is True

    store = memory_graph.MemoryGraphStore(tmp_path / "groups", group_id)
    exported = store.export_graph()
    assert "短句接梗" in exported["style"]["profile"]
    prompt_ctx = store.render_prompt_context("随便聊聊")
    assert "本群发言风格基线" in prompt_ctx
    assert "短句接梗" in prompt_ctx


def test_needs_review_flag_and_prompt_isolation(tmp_path: Path):
    store = memory_graph.MemoryGraphStore(tmp_path, 975688631)
    parsed = {
        "slang": [
            {
                "term": "神秘暗语X",
                "aliases": [],
                "meaning": "群内用来指代通宵打排位的黑话",
                "confidence": 0.52,
                "needs_review": True,
            }
        ],
        "people": [],
        "claims": [],
        "episodes": [],
    }
    memory_distiller._apply_incremental_parsed(store, parsed, ts_start="2026-12-01 17:00", ts_end="2026-12-01 17:05")
    exported = store.export_graph()
    assert exported["stats"]["needs_review"] == 1
    ent = exported["entities"][0]
    assert ent["status"] == "needs_review"
    assert ent["summary"] == "群内用来指代通宵打排位的黑话"
    assert "待人工判断" not in ent["summary"]
    # Must NOT leak into prompt before human approval
    assert "神秘暗语X" not in store.render_prompt_context("神秘暗语X 是什么")
    # Once human approves & locks it, it immediately enters prompt context
    store.update_entity(ent["id"], summary="群里用来指代通宵打排位", status="locked")
    assert "神秘暗语X" in store.render_prompt_context("今晚又要神秘暗语X吗")


def test_human_approved_and_rejected_items_never_reappear_in_review(tmp_path: Path):
    group_id = 975688631
    store = memory_graph.MemoryGraphStore(tmp_path / "groups", group_id)

    # 1. Distiller creates two needs_review items
    eid_ok = store.upsert_entity(
        kind="slang", canonical_name="好梗A", summary="群里常用好梗", confidence=0.55, status="needs_review",
    )
    eid_bad = store.upsert_entity(
        kind="slang", canonical_name="废词B", summary="一次性口误", confidence=0.50, status="needs_review",
    )
    assert store.pending_review_count() == 2

    # 2. Human clicks "确认生效" on 好梗A (sets confirmed + confidence=1.0) and "驳回屏蔽" on 废词B (sets archived)
    store.update_entity(eid_ok, summary="人工确认后的准确释义", status="confirmed", confidence=1.0)
    store.update_entity(eid_bad, status="archived")
    assert store.pending_review_count() == 0

    # 3. Next day incremental distillation re-encounters BOTH terms (even under another kind or low confidence)
    store.upsert_entity(kind="topic", canonical_name="好梗A", summary="被模型重写", confidence=0.45, status="needs_review")
    store.upsert_entity(kind="slang", canonical_name="废词B", summary="又出现了", confidence=0.52, status="needs_review")
    assert store.pending_review_count() == 0
    ents = store.export_graph()["entities"]
    assert len(ents) == 1
    assert ents[0]["canonical_name"] == "好梗A"
    assert ents[0]["status"] == "confirmed"
    assert ents[0]["summary"] == "人工确认后的准确释义"

    # 4. Nightly review tries to demote 好梗A (and an auto-confirmed 好梗C) back to needs_review
    eid_auto = store.upsert_entity(kind="slang", canonical_name="好梗C", summary="自动生效梗", confidence=0.82, status="confirmed")

    async def fake_nightly_llm(messages, tools, *, config, allow_tools=False, json_output=False):
        payload = {
            "merge_entities": [],
            "update_entities": [
                {"id": eid_ok, "summary": "试图覆盖人工释义", "status": "needs_review", "add_aliases": ["A梗"]},
                {"id": eid_auto, "summary": "精炼后的自动生效梗", "status": "needs_review", "add_aliases": []},
            ],
            "supersede_claims": [],
            "add_claims": [],
            "review_note": "测试夜间防退回",
        }
        return native_chat.Turn(ok=True, message={"role": "assistant", "content": json.dumps(payload, ensure_ascii=False)})

    rt = SimpleNamespace(
        GROUP_CONFIG_DIR=tmp_path / "groups",
        fallback_text_http_config=lambda: {"base_url": "http://mock", "api_key_env": "K", "model": "smart-model"},
        primary_text_http_config_for_group=lambda gid: {"base_url": "http://mock", "api_key_env": "K", "model": "fast-model"},
        model_client=SimpleNamespace(OpenAICompatibleTextConfig=lambda **kw: SimpleNamespace(**kw)),
        native_chat=SimpleNamespace(complete=fake_nightly_llm),
    )
    asyncio.run(memory_distiller.run_nightly_review(rt, group_id=group_id))

    assert store.pending_review_count() == 0
    after = {e["canonical_name"]: e for e in store.export_graph()["entities"]}
    assert after["好梗A"]["status"] == "confirmed"
    assert after["好梗A"]["summary"] == "人工确认后的准确释义"
    assert any(a["alias"] == "A梗" for a in after["好梗A"]["aliases"])
    assert after["好梗C"]["status"] == "confirmed"
    assert after["好梗C"]["summary"] == "精炼后的自动生效梗"
