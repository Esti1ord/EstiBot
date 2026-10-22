import asyncio
import sqlite3
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import image_memory, memory_tools, media, speaker_identity


@pytest.fixture
def store(tmp_path):
    tmp_path.chmod(0o700)
    return image_memory.ImageMemory(tmp_path / "101")


def source(key="a" * 64, at=1000):
    return SimpleNamespace(turn_key=key, observed_at=at, speaker_key="speaker")


def search(store, query="", *, now=1001, keys=None):
    eligible = {s.turn_key: s for s in (keys if keys is not None else [source()])}
    return store.search(query, eligible=eligible, matches=memory_tools.matches, now=now)


def test_restart_dedupe_and_untrusted_provenance(store):
    assert store.put(("a" * 64,), "红色猫咪截图", kind="basic", now=1000)
    assert store.put(("a" * 64,), "红色猫咪截图（文字更新）", kind="basic", now=1001)
    restarted = image_memory.ImageMemory(store.directory)
    text = search(restarted, "猫咪")
    assert "文字更新" in text and "不是发图者的主张" in text
    assert "来源" in text and speaker_identity.account_label(source().speaker_key) in text and "a" * 64 not in text
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT count(*) FROM observations").fetchone()[0] == 1
    assert store.path.stat().st_mode & 0o777 == 0o600
    assert store.directory.stat().st_mode & 0o777 == 0o700


def test_deleted_disabled_missing_or_other_group_sources_cannot_be_recalled(store):
    store.put(("a" * 64,), "隐藏观察", kind="basic", now=1000)
    assert "隐藏观察" not in search(store, keys=[])
    assert "隐藏观察" not in search(store, keys=[source("b" * 64)])


def test_deep_batch_requires_all_original_sources_and_keeps_question(store):
    store.put(("a" * 64, "b" * 64), "右图与左图不同", kind="deep", question="对比差异", now=1000)
    assert "右图" not in search(store)
    text = search(store, keys=[source(), source("b" * 64)])
    assert "对比差异" in text and "深度核对" in text


def test_retention_no_refresh_on_duplicate_and_entry_cap(store):
    store.days = 1
    store.max_entries = 2
    for n in range(3):
        store.put(("a" * 64,), f"观察{n}", kind="basic", discriminator=str(n), now=1000+n)
    assert "观察0" not in search(store, now=1003)
    store.put(("a" * 64,), "更新", kind="basic", discriminator="1", now=5000)
    assert "更新" not in search(store, now=1001+86401)


def test_byte_cap_text_cap_urls_and_secrets(store):
    store.max_bytes = 1024
    store.max_chars = 400
    for n in range(3):
        store.put(("a" * 64,), str(n) + "x" * 600, kind="basic", discriminator=str(n), now=1000+n)
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT sum(size) FROM observations").fetchone()[0] <= 1024
        assert db.execute("SELECT max(length(body)) FROM observations").fetchone()[0] <= 400
    assert image_memory.clean("网址 https://example.test/private?q=token", 100) == "网址 [链接省略]"
    assert not store.put(("a" * 64,), "sk-" + "x" * 48, kind="basic")


def test_unsafe_paths_and_missing_read_do_not_create(store, tmp_path):
    assert "尚无" in search(store)
    assert not store.directory.exists()
    store.directory.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        store.put(("a" * 64,), "test", kind="basic")


def test_search_images_tool_uses_fresh_eligibility(store):
    store.put(("a" * 64,), "天文图片", kind="basic", now=1000)
    turns = [source()]
    owner = memory_tools.MemoryTools(SimpleNamespace(history_sources=lambda **kw: tuple(turns)),
                                    None, now=1001, image_store=store)
    action = {"action": "search_images", "query": "天文"}
    assert "天文图片" in owner.execute(action)
    turns.clear()
    assert "天文图片" not in owner.execute(action)


def test_model_can_choose_image_search():
    replies = iter(['{"action":"search_images","query":"猫"}', '{"action":"answer","sources":[1]}'])
    async def decide(*args):
        return next(replies)
    async def execute(action):
        assert action["action"] == "search_images"
        return "机器观察：猫"
    result = asyncio.run(memory_tools.recall("上次图片是什么", decide=decide, execute=execute))
    assert "机器观察：猫" in result


def test_runtime_binds_quote_and_persists_only_success(monkeypatch, store):
    import bridge as b
    monkeypatch.setattr(b, "IMAGE_MEMORY_ENABLED", True)
    monkeypatch.setattr(b, "EPISODIC_MEMORY_SETTINGS", SimpleNamespace(learning_active=lambda gid: True))
    monkeypatch.setattr(b, "episodic_memory_service_runtime", lambda: SimpleNamespace(
        opaque_key=lambda gid, ns, mid: ("a" if str(mid) == "11" else "b") * 64))
    quoted = media.MediaRef(index=0, type="image", file_id="original")
    monkeypatch.setattr(b, "recent_message_by_id", lambda gid, mid: {"media_refs": [quoted]})
    event = {"message_type": "group", "group_id": 101, "message_id": 22,
             "message": [{"type": "reply", "data": {"id": "11"}}]}
    sources = b.image_memory_sources(event, [quoted])
    assert sources == {0: "a" * 64}
    monkeypatch.setattr(b, "image_memory_store", lambda gid: store)
    asyncio.run(b.persist_image_results(101, sources, [
        media.MediaRecognition(0, "image", "error", text="不应保存"),
        media.MediaRecognition(0, "image", "ok", description="画面有一只猫"),
    ]))
    assert "画面有一只猫" in search(store, now=__import__('time').time())
    assert "不应保存" not in search(store, now=__import__('time').time())
    event["message_type"] = "private"
    assert b.image_memory_sources(event, [quoted]) == {}


def test_runtime_store_default_capacity_is_not_clamped_to_ocr_integer_limit(monkeypatch, tmp_path):
    import bridge as b
    monkeypatch.setattr(b, "IMAGE_MEMORY_ENABLED", True)
    monkeypatch.setattr(b, "GROUP_CONFIG_DIR", tmp_path)
    monkeypatch.setattr(b, "EPISODIC_MEMORY_SETTINGS", SimpleNamespace(permits=lambda gid: True))
    monkeypatch.delenv("IMAGE_MEMORY_MAX_BYTES", raising=False)
    assert b.image_memory_store(101).max_bytes == 32 * 1024 * 1024


def test_runtime_persists_late_semantic_completion_without_second_provider(monkeypatch):
    from test_vision_review import bridge
    b = bridge(monkeypatch)
    monkeypatch.setattr(b, "OCR_LOCAL_ENABLED", True)
    monkeypatch.setattr(b, "image_memory_sources", lambda *args: {0: "a" * 64})
    refs = [media.MediaRef(0, "image", file_id="invented")]
    monkeypatch.setattr(b, "media_refs_for_event", lambda *args, **kw: refs)
    saved = []
    async def persist(gid, sources, results, **kw):
        saved.extend(r.text for r in results)
    monkeypatch.setattr(b, "persist_image_results", persist)
    async def run():
        async def later():
            await asyncio.sleep(.01)
            return [media.MediaRecognition(0, "image", "ok", text="晚到语义结果")]
        task = asyncio.create_task(later())
        async def progressive(*args, **kw):
            return {"results": [media.MediaRecognition(0, "image", "ok", text="本地文字")],
                    "_semantic_task": task, "media_context": "本地文字"}
        monkeypatch.setattr(b, "recognize_direct_media_progressive", progressive)
        await b.recognize_media_for_event({"group_id": 101, "message_type": "group"}, route="direct")
        await asyncio.gather(*list(b._ocr_context_tasks))
    asyncio.run(run())
    assert saved == ["本地文字", "晚到语义结果"]


def test_runtime_write_failure_is_nonfatal(monkeypatch):
    import bridge as b
    monkeypatch.setattr(b, "image_memory_store", lambda gid: SimpleNamespace(
        put=lambda *args, **kw: (_ for _ in ()).throw(OSError("private path"))))
    logs = []
    monkeypatch.setattr(b, "log", logs.append)
    asyncio.run(b.persist_image_results(101, {0: "a" * 64}, [media.MediaRecognition(0, "image", "ok", text="图片内容")]))
    assert logs == [{"type": "image_memory_write", "status": "error"}]
