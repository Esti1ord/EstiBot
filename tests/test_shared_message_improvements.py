"""Invented rich-message continuity, source attribution and latency seams."""
import asyncio
import json
from qq_hermes_bridge import chat_archive, media, message_content, native_chat, onebot, shared_messages
from test_shared_messages import event, owner, run, seg
from test_memory_tools import NOW, add_turn, setup_store
from test_direct_reply_inflight import configure_bridge, load_bridge_module


def forward(*nodes):
    return [seg("forward", content=[seg("node", nickname=name, content=body) for name, body in nodes])]


def test_inline_text_keeps_boundary_and_correction_without_rpc():
    message = forward(("甲", "先去东门"), ("乙", "我以为是西门"), ("甲", "更正为北门"))
    message.append(seg("text", text="用户补充：只问最终地点"))
    text = onebot.message_to_text(message)
    assert "[转发作者：甲] 更正为北门" in text
    assert "[转发记录结束]\n用户补充" in text
    subject = owner(message)
    asyncio.run(subject.prepare_inline())
    assert subject.catalog()[0]["正文完整"]
    assert "北门" in subject.catalog()[0]["预览"]
    assert run(subject)["complete"]


def test_long_inline_preview_does_not_limit_full_reader():
    message = forward(("甲", "旧讨论"*8000), ("乙", "最终更正为北门"))
    subject = owner(message)
    asyncio.run(subject.prepare_inline())
    assert not subject.catalog()[0]["正文完整"]
    result = run(subject, find="最终更正")
    assert result["complete"] and "北门" in result["text"]
    assert result["continued_authors"]


def test_empty_forward_is_complete_and_never_fetches():
    subject = owner([seg("forward", id="empty", content=[])])
    assert run(subject)["complete"]


def test_partial_preview_does_not_poison_remote_read_or_persistence():
    calls, retained = [], []
    async def fetch(ident, timeout):
        calls.append(ident)
        return {"status": "ok", "retcode": 0, "data": {"messages": [seg("node", nickname="甲", content="最终北门")]}}
    async def keep(record, text, complete, snapshot):
        retained.append((text, complete, snapshot))
    subject = owner([seg("forward", id="received")], fetch=fetch, on_read=keep)
    asyncio.run(subject.prepare_inline())
    result = run(subject)
    assert result["complete"] and calls == ["received"]
    assert retained[0][1] and "北门" in retained[0][0]
    second = owner(retained[0][2]["message"])
    asyncio.run(second.prepare_inline())
    assert second.catalog()[0]["正文完整"] and "北门" in second.catalog()[0]["预览"]


def test_machine_image_description_and_tool_number_are_not_persisted():
    saved = []
    async def keep(record, text, complete, snapshot):saved.append(text)
    message = forward(("甲", [seg("image", file="synthetic"), seg("text", text="收到的文字")]))
    subject = owner(message, image_text=lambda s: "[open_images 编号 1；已有识别：机器秘密观察]", on_read=keep)
    assert "机器秘密观察" in run(subject)["text"]
    assert "收到的文字" in saved[0] and "[图片]" in saved[0]
    assert "机器秘密观察" not in saved[0] and "open_images" not in saved[0]


def test_recall_during_persistence_also_revokes_tool_result():
    available = [True]
    async def keep(*args):available[0] = False
    subject = owner(forward(("甲", "北门")), available=lambda _:available[0], on_read=keep)
    assert run(subject)["error"] == "message_no_longer_available"


def test_quoted_record_uses_original_archive_owner():
    message = forward(("原作者", "北门"))
    incoming = event([seg("reply", id="6", message=message)])
    records = shared_messages.records_for_event(incoming, [], 101)
    assert records[0].parent_id == "7" and records[0].archive_id == "6"


def test_card_semantic_fields_exclude_app_clutter_but_keep_link():
    card = {"prompt": "应用通知", "name": "杂项应用", "meta": {"news": {
        "title": "实际标题", "desc": "实际摘要", "tag": "分类杂项", "url": "https://example.com/page"}}}
    text = onebot.message_to_text([seg("json", data=card)])
    assert all(s in text for s in ("实际标题", "实际摘要", "https://example.com/page"))
    assert all(s not in text for s in ("应用通知", "杂项应用", "分类杂项"))


def test_markdown_keeps_public_target_and_drops_qq_navigation():
    text = onebot.message_to_text([seg("markdown", content="# 结果\n[资料](https://example.com/a) [按钮](mqqapi://action) ![截图](https://example.com/image.png)")])
    assert "https://example.com/a" in text and "mqqapi" not in text
    assert "[图片：截图]" in text and "image.png" not in text


def test_expression_names_and_sticker_image_handoff():
    assert "笑哭" in onebot.message_to_text([seg("face", id=182)])
    assert "新表情" in onebot.message_to_text([seg("face", id=999, raw={"faceText": "/新表情"})])
    sticker = seg("mface", emoji_id="invented-sticker", summary="[赞同]", url="https://example.com/sticker")
    assert onebot.message_to_text([sticker]) == "[表情包：赞同]"
    assert not media.extract_media_refs([sticker])  # No automatic paid sticker OCR.
    refs = media.extract_media_refs([sticker], include_stickers=True)
    assert len(refs) == 1 and refs[0].type == "image" and refs[0].file_id == "invented-sticker"


def test_persisted_shared_history_preserves_original_and_reloads(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo, text="[forward]")
    original = next(archive.config.root.glob("101/*/*.jsonl"))
    before = original.read_bytes()
    text = onebot.message_to_text(forward(("内部作者", "最终北门")))
    assert archive.enrich_shared(101, "1", text, True) == "stored"
    assert original.read_bytes() == before
    # Ordinary archive inventory remains usable alongside supplemental text.
    assert chat_archive.read_group_jsonl_batch(archive.config, 101).status == "ok"
    action = {"action": "search_history", "query": "北门"}
    result = tool.execute(action)
    assert "内部作者" in result and "分享者" in result and "北门" in result
    restarted = type(tool)(repo, tool.reader, now=NOW+100)
    assert "北门" in restarted.execute(action)
    repo.set_enabled("episode-a", False)
    assert "北门" not in restarted.execute(action)


def test_recall_suppresses_enrichment_even_in_warm_history_session(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo, text="[forward]")
    assert archive.enrich_shared(101, "1", "[转发作者：甲] 北门", True) == "stored"
    action = {"action": "search_history", "query": "北门"}
    assert "北门" in tool.execute(action)
    assert archive.revoke_shared(101, "1") == "stored"
    assert "北门" not in tool.execute(action)


def test_recall_also_suppresses_already_inline_archived_body(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo, text="[转发作者：甲] 原始正文北门")
    action = {"action":"search_history", "query":"北门"}
    assert "北门" in tool.execute(action)
    archive.revoke_shared(101, "1")
    assert "北门" not in tool.execute(action)


def test_enrichment_fingerprint_group_and_filesystem_binding(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo, text="[forward]")
    archive.enrich_shared(101, "1", "北门", True)
    path = next(archive.config.root.glob("101/*/*.shared"))
    row = json.loads(path.read_text())
    for field, value in (("parent", "fake"), ("group_id", 202)):
        path.write_text(json.dumps({**row, field:value})+"\n")
        assert "北门" not in tool.execute({"action":"search_history", "query":"北门"})
    path.unlink()
    target = tmp_path / "foreign"
    target.write_text(json.dumps(row)+"\n")
    path.symlink_to(target)
    assert "北门" not in tool.execute({"action":"search_history", "query":"北门"})


def test_long_shared_history_finds_correction_beyond_archive_limit(tmp_path):
    service, archive, repo, tool = setup_store(tmp_path)
    add_turn(service, archive, repo, text="[forward]")
    text = onebot.message_to_text(forward(("甲", "初步讨论"))) + "旧讨论"*7000 + "\n[转发作者：乙] 最终北门"
    assert archive.enrich_shared(101, "1", text, True) == "stored"
    result = tool.execute({"action":"search_history", "query":"最终北门"})
    assert "最终北门" in result and "转发作者：乙" in result


def configure_native(bridge, monkeypatch):
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "direct_text_http_config_for_group", lambda *a, **kw: {"base_url":"https://example.com/v1", "model":"fixture", "api_key_env":"INVENTED"})
    monkeypatch.setattr(bridge, "model_fallback_available", lambda *a, **kw:False)
    monkeypatch.setattr(bridge, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(bridge, "OCR_MODEL_REVIEW_ENABLED", False)
    monkeypatch.setattr(bridge, "review_generated_reply", lambda text:text)
    monkeypatch.setattr(bridge, "finalize_direct_reply", lambda text:text)


def test_native_short_forward_answers_in_one_model_round_with_self_named(monkeypatch):
    bridge = load_bridge_module()
    configure_native(bridge, monkeypatch)
    incoming = {**event(forward(("甲", [seg("at", qq="999"), seg("text", text="更正为北门")]), ("乙", "收到")), group=bridge.TARGET_GROUP_ID), "post_type":"message", "self_id":999}
    bridge.remember_message(incoming)
    sessions = []
    async def complete(session, schemas, **kwargs):
        sessions.append([dict(message) for message in session])
        return native_chat.Turn(True, {"role":"assistant", "content":"甲更正为北门。"})
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply("最终地点在哪？", bridge.TARGET_GROUP_ID, incoming, {}, "最终地点在哪？"))
    assert result["ok"] and len(sessions) == 1
    session = sessions[0]
    catalog = next(m["content"] for m in session if "本轮可读分享/转发目录" in m["content"])
    directory, _ = json.JSONDecoder().raw_decode(catalog.split("本轮可读分享/转发目录", 1)[1].split("\n", 1)[1].lstrip())
    assert "北门" in catalog and directory[0]["正文完整"] is True
    assert "机器人自己，非当前点名" in catalog
    assert "最终地点在哪？" in session[-1]["content"]
    assert session[-1]["role"] == "user"


def test_content_md5_cache_survives_expiring_link_without_provider_call(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    first = media.MediaRef(index=0, type="image", file_id="a"*32+".image", url="https://example.com/a?old")
    later = media.MediaRef(index=1, type="image", file_id="A"*32+".image", url="https://example.com/a?new")
    result = media.MediaRecognition(0, "image", "ok", text="已有北门说明")
    bridge.store_ocr_reference_result(first, result, policy_key="fixture", route="direct")
    assert bridge.cached_ocr_reference_result(later, policy_key="fixture", route="direct").text == "已有北门说明"
    assert bridge.cached_ocr_reference_result(later, policy_key="other", route="direct") is None
    assert bridge.ocr_cache_key(media.MediaRef(0, "image", file_id="arbitrary", url="old")) != bridge.ocr_cache_key(media.MediaRef(0, "image", file_id="arbitrary", url="new"))


def test_runtime_fetched_body_survives_context_reload_and_next_reply(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    configure_native(bridge, monkeypatch)
    archive = chat_archive.ChatArchive(chat_archive.config_from_values("true", "jsonl", str(tmp_path/"archive"), "12000"))
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_CONFIG", archive.config)
    monkeypatch.setattr(bridge, "CHAT_ARCHIVE_SERVICE", archive)
    monkeypatch.setattr(bridge, "CONTEXT_CACHE_FILE", tmp_path/"context.jsonl")
    monkeypatch.setattr(bridge, "CONTEXT_PERSIST_ENABLED", True)
    incoming = {**event([seg("forward", id="received")], group=bridge.TARGET_GROUP_ID), "post_type":"message", "time":NOW, "self_id":999}
    assert archive.archive_inbound(incoming) == "stored"
    bridge.remember_message(incoming)
    calls = []
    async def fetch(ident, timeout):
        calls.append(ident)
        return {"status":"ok", "retcode":0, "data":{"messages":[seg("node", nickname="内部甲", content="最终北门")]}}
    rounds = []
    async def complete(session, schemas, **kwargs):
        rounds.append(1)
        if len(rounds) == 1:
            return native_chat.Turn(True, {"role":"assistant", "content":"", "tool_calls":[{"id":"read", "type":"function", "function":{"name":"read_shared_message", "arguments":'{"record":1}'}}]})
        assert "北门" in json.dumps(session, ensure_ascii=False)
        return native_chat.Turn(True, {"role":"assistant", "content":"内部甲更正为北门。"})
    monkeypatch.setattr(bridge, "fetch_forward_message", fetch)
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    assert asyncio.run(bridge.generate_direct_agent_reply("最终地点？", bridge.TARGET_GROUP_ID, incoming, {}, "最终地点？"))[0]["ok"]
    assert calls == ["received"] and len(rounds) == 2
    bridge.load_context_cache()
    retained = bridge.recent_message_by_id(bridge.TARGET_GROUP_ID, "7")
    assert "北门" in retained["text"] and "分享资料" in retained["text"]
    later = {**event([seg("text", text="是谁更正的？")], mid=8, group=bridge.TARGET_GROUP_ID), "post_type":"message"}
    bridge.remember_message(later)
    assert asyncio.run(bridge.generate_direct_agent_reply("是谁更正的？", bridge.TARGET_GROUP_ID, later, {}, "是谁更正的？"))[0]["ok"]
    assert calls == ["received"] and len(rounds) == 3
    assert len(list(archive.config.root.glob("*/*/*.shared"))) == 1


def test_inline_cached_image_and_same_name_author_labels_need_no_inspection(monkeypatch):
    bridge = load_bridge_module()
    configure_native(bridge, monkeypatch)
    monkeypatch.setattr(bridge, "OCR_MODEL_REVIEW_ENABLED", True)
    monkeypatch.setattr(bridge, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(bridge, "ocr_enabled_for_route", lambda *a: True)
    monkeypatch.setattr(bridge, "deep_vision_provider", lambda:object())
    monkeypatch.setattr(bridge, "cached_ocr_reference_result", lambda *a, **kw:media.MediaRecognition(0,"image","ok",text="已有图内北门说明"))
    async def forbidden(*args, **kwargs):raise AssertionError("No automatic inspection")
    monkeypatch.setattr(bridge, "inspect_selected_images", forbidden)
    nodes = [dict(sender={"nickname":"同名", "user_id":uid}, message=[seg("image", file="a"*32+".image")]) for uid in (33,44)]
    incoming = {**event([seg("forward", content=nodes)], group=bridge.TARGET_GROUP_ID), "post_type":"message", "self_id":999}
    bridge.remember_message(incoming)
    seen_images = []
    async def complete(session, schemas, **kwargs):
        content = next(m["content"] for m in session if "本轮可读分享/转发目录" in m["content"])
        assert "已有图内北门说明" in content
        images = next(json.loads(block.split("\n", 1)[1]) for block in content.split("\n\n")
                      if block.startswith("图片来源目录"))
        seen_images.extend(images)
        accounts = bridge.account_roster_for_event(incoming)
        assert accounts.label(33) in content and accounts.label(44) in content and accounts.label(33) != accounts.label(44)
        return native_chat.Turn(True, {"role":"assistant", "content":"已有识别说明里写的是北门。"})
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    assert asyncio.run(bridge.generate_direct_agent_reply("图上地点？", bridge.TARGET_GROUP_ID, incoming, {}, "图上地点？"))[0]["ok"]
    assert [item["image"] for item in seen_images] == list(range(1, len(seen_images) + 1))
    shared = [item for item in seen_images if item["relation"] == "shared"]
    assert shared and all("author" not in item for item in shared)


def test_nontext_labels_cannot_create_live_name_trigger(monkeypatch):
    bridge = load_bridge_module()
    configure_bridge(bridge)
    monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ["Esti"])
    incoming = event([seg("mface", summary="Esti"), seg("file", name="Esti.txt"), seg("face", raw={"faceText":"Esti"})])
    assert not bridge.is_name_mention(incoming)
