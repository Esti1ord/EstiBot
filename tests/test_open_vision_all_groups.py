"""All connected groups can inspect images across ordinary follow-ups."""
import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import answer_tools, image_memory, media, reply_images, reply_actions
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP, configure_native


def record(mid, user, file, *, group=GROUP):
    return {"group_id": group, "message_id": mid, "user_id": user,
            "name": "成员" + str(user), "text": "[图片]",
            "media_refs": [media.MediaRef(0, "image", file_id=file)]}


def test_two_separate_posts_are_selectable_in_a_text_only_followup():
    event = make_at_event(message_id=51, text="结合刚才两张图看")
    images = reply_images.build(event, [], [record(11, 222, "left"), record(12, 333, "right"),
                                          record(13, 444, "other", group=7)])
    assert [(i.ref.index, i.ref.file_id, i.user_id, i.message_id) for i in images] == [
        (0, "left", "222", "11"), (1, "right", "333", "12")]
    assert all(i.relation == "recent" for i in images)
    assert not reply_images.build({**event, "message_type": "private"}, [], [record(11, 222, "left")])


def test_current_and_quoted_images_take_priority_without_duplicate_slots():
    event = make_at_event(message_id=51)
    event["message"] += [{"type": "image", "data": {"file": "current"}},
                          {"type": "reply", "data": {"id": "12"}}]
    recent = [record(11, 222, "left"), record(12, 333, "right")]
    images = reply_images.build(event, [media.MediaRef(0, "image", "current"), recent[1]["media_refs"][0]], recent)
    assert [(i.ref.file_id, i.relation) for i in images] == [
        ("current", "current"), ("right", "quoted"), ("left", "recent")]
    assert images[1].user_id == "333"


def test_newest_image_window_retains_chronological_order():
    recent = [record(i, 222, str(i)) for i in range(40)]
    images = reply_images.build(make_at_event(message_id=51), [], recent)
    assert len(images) == reply_images.MAX_DIRECTORY_IMAGES
    assert [i.ref.file_id for i in images] == [str(i) for i in range(8, 40)]


def test_background_image_access_ignores_legacy_group_list(monkeypatch):
    b = configure_native(monkeypatch)
    monkeypatch.setattr(b, "OCR_CONTEXT_GROUP_IDS", {GROUP})
    assert b.ocr_context_enabled_for_group(GROUP)
    assert b.ocr_context_enabled_for_group(GROUP + 1)
    assert not b.ocr_context_enabled_for_group(None)


def test_image_storage_and_recent_sources_do_not_require_episode_permission(monkeypatch, tmp_path):
    b = configure_native(monkeypatch)
    monkeypatch.setattr(b, "IMAGE_MEMORY_ENABLED", True)
    monkeypatch.setattr(b, "GROUP_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(b, "EPISODIC_MEMORY_SETTINGS", SimpleNamespace(
        permits=lambda _: False, learning_active=lambda _: False))
    monkeypatch.setattr(b, "episodic_memory_service_runtime", lambda: SimpleNamespace(
        opaque_key=lambda gid, ns, mid: "a" * 64 if str(mid) == "11" else "b" * 64))
    recent = [record(11, 222, "left")]
    monkeypatch.setattr(b, "recent_messages_for_group", lambda _: recent)
    assert b.image_memory_store(GROUP) is not None
    event = make_at_event(message_id=51)
    assert b.image_memory_sources(event, [recent[0]["media_refs"][0]]) == {0: "a" * 64}


def test_image_search_tool_available_without_text_memory_permission():
    tools = answer_tools.enabled_tools(web=False, memory=False, images=True, image_memory=True)
    assert {t["function"]["name"] for t in tools} == {"open_images", "search_images"}


@pytest.mark.parametrize("group", [GROUP, GROUP + 1])
def test_followup_inspects_two_originals_from_snapshot_in_any_group(monkeypatch, group):
    b = configure_native(monkeypatch)
    monkeypatch.setattr(b, "OCR_ENABLED", True)
    monkeypatch.setattr(b, "OCR_MODEL_REVIEW_ENABLED", True)
    monkeypatch.setattr(b, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(b, "IMAGE_MEMORY_ENABLED", False)
    monkeypatch.setattr(b, "ocr_enabled_for_route", lambda _: True)
    monkeypatch.setattr(b, "cached_ocr_reference_result", lambda *a, **k: None)
    event = {**make_at_event(message_id=51, text="一起看刚才两张"), "group_id": group}
    original = [record(11, 222, "left", group=group), record(12, 333, "right", group=group)]
    selected = b.reply_actions.build(event, original, b.account_roster_for_event(event))
    snapshot = reply_actions.ContextSnapshot.capture(selected, original, "")
    monkeypatch.setattr(b, "recent_messages_for_group", lambda _: [record(13, 444, "late", group=group)])
    seen, inspected = [], []
    responses = iter([turn(calls=[("open_images", {"images": [1, 2], "question": "对比两图"})]), turn("两张图不同。")])
    async def complete(session, schemas, **kw):
        seen.append(session)
        assert "open_images" in {s["function"]["name"] for s in schemas}
        return next(responses)
    async def inspect(gid, refs, focus, timeout):
        inspected.append((gid, [r.file_id for r in refs]))
        return "虚构证据：左图蓝色，右图红色"
    monkeypatch.setattr(b.native_chat, "complete", complete)
    monkeypatch.setattr(b, "inspect_selected_images", inspect)
    intent = {"_reply_action_targets": selected, "_reply_context_snapshot": snapshot}
    result, _ = asyncio.run(b.generate_direct_agent_reply("虚构问题", group, event, intent, "一起看刚才两张"))
    assert result["ok"] and inspected == [(group, ["left", "right"])]
    directories = [json.loads(block.split("\n", 1)[1])
                   for m in seen[0] for block in str(m.get("content", "")).split("\n\n")
                   if block.startswith("图片来源目录")]
    assert directories and any(item["relation"] == "recent" for rows in directories for item in rows)


def test_successful_observation_reused_without_episode_registration(monkeypatch, tmp_path):
    b = configure_native(monkeypatch)
    tmp_path.chmod(0o700)
    store = image_memory.ImageMemory(tmp_path / str(GROUP))
    store.put(("a" * 64,), "虚构证据：图里有红色方框", kind="deep", question="看内容")
    monkeypatch.setattr(b, "IMAGE_MEMORY_ENABLED", True)
    monkeypatch.setattr(b, "OCR_ENABLED", True)
    monkeypatch.setattr(b, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(b, "ocr_enabled_for_route", lambda _: True)
    monkeypatch.setattr(b, "cached_ocr_reference_result", lambda *a, **k: None)
    monkeypatch.setattr(b, "image_memory_store", lambda _: store)
    monkeypatch.setattr(b, "EPISODIC_MEMORY_SETTINGS", replace(b.EPISODIC_MEMORY_SETTINGS,
        all_groups=False, allowed_group_ids=frozenset()))
    monkeypatch.setattr(b, "episodic_memory_service_runtime", lambda: SimpleNamespace(
        opaque_key=lambda *args: "a" * 64))
    original = [record(11, 222, "left")]
    monkeypatch.setattr(b, "recent_messages_for_group", lambda _: original)
    event = make_at_event(message_id=51, text="刚才那张是什么")
    async def complete(session, schemas, **kw):
        assert any("图里有红色方框" in str(m.get("content")) for m in session)
        return turn("图里有红色方框。")
    monkeypatch.setattr(b.native_chat, "complete", complete)
    monkeypatch.setattr(b, "inspect_selected_images", lambda *args: pytest.fail("reuse observation"))
    result, _ = asyncio.run(b.generate_direct_agent_reply("虚构问题", GROUP, event, {}, "刚才那张是什么"))
    assert result["ok"]


def test_recalled_image_not_in_directory_or_eligible_observations():
    event = make_at_event(message_id=51)
    original = [record(11, 222, "left"), record(12, 333, "right")]
    from test_reply_actions import targets
    snapshot = reply_actions.ContextSnapshot.capture(targets(event), original, "").without("11")
    images = reply_images.build(event, [], list(snapshot.messages))
    assert [i.message_id for i in images] == ["12"]


def test_restored_context_keeps_two_images_in_one_message_selectable():
    event = make_at_event(message_id=51)
    old = {"message_id": 11, "user_id": 222, "name": "成员", "text": "[图片][图片]"}
    images = reply_images.build(event, [], [old])
    assert len(images) == 2 and all(i.needs_lookup for i in images)
    response = {"status": "ok", "retcode": 0, "data": {"message_id": 11, "group_id": GROUP,
        "user_id": 222, "message_type": "group", "message": [
            {"type": "image", "data": {"file": "left"}}, {"type": "image", "data": {"file": "right"}}]}}
    assert [reply_images.restore(i, response, GROUP).file_id for i in images] == ["left", "right"]
    assert reply_images.restore(images[0], response, 7) is None
    response["data"]["user_id"] = 333
    assert reply_images.restore(images[0], response, GROUP) is None


def test_text_only_followup_recovers_originals_once_after_restart(monkeypatch):
    b = configure_native(monkeypatch)
    monkeypatch.setattr(b, "OCR_ENABLED", True)
    monkeypatch.setattr(b, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(b, "OCR_MODEL_REVIEW_ENABLED", True)
    monkeypatch.setattr(b, "IMAGE_MEMORY_ENABLED", False)
    monkeypatch.setattr(b, "ocr_enabled_for_route", lambda _: True)
    monkeypatch.setattr(b, "cached_ocr_reference_result", lambda *a, **kw: None)
    monkeypatch.setattr(b, "recent_messages_for_group", lambda _: [
        {"message_id": 11, "user_id": 222, "name": "成员", "text": "[图片][图片]"}])
    event = make_at_event(message_id=51, text="一起看两张图")
    calls, inspected = [], []
    async def fetch(mid):
        calls.append(mid)
        return {"status": "ok", "retcode": 0, "data": {"group_id": GROUP, "message_id": 11,
            "user_id": 222, "message_type": "group", "message": [
                {"type": "image", "data": {"file": "left"}}, {"type": "image", "data": {"file": "right"}}]}}
    async def inspect(gid, refs, *args):
        inspected.append([r.file_id for r in refs])
        return "虚构差异：左右颜色不同"
    responses = iter([turn(calls=[("open_images", {"images": [1, 2], "question": "对比"})]), turn("颜色不同。")])
    async def complete(*args, **kwargs):
        return next(responses)
    monkeypatch.setattr(b, "fetch_quoted_message", fetch)
    monkeypatch.setattr(b, "inspect_selected_images", inspect)
    monkeypatch.setattr(b.native_chat, "complete", complete)
    result, _ = asyncio.run(b.generate_direct_agent_reply("虚构问题", GROUP, event, {}, "一起看两张图"))
    assert result["ok"] and calls == ["11"] and inspected == [["left", "right"]]
