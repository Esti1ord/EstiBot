import asyncio
import importlib.util
import json
import os
import stat
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from qq_hermes_bridge import chat_archive


BRIDGE_PATH = Path(__file__).resolve().parents[1] / "bridge.py"
FIXED_NOW = datetime(2026, 7, 22, 13, 14, 15, tzinfo=timezone.utc)


def load_bridge_module():
    spec = importlib.util.spec_from_file_location("bridge_archive_under_test", BRIDGE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def config(root: Path, archive_format="both", limit="12000"):
    return chat_archive.config_from_values("true", archive_format, str(root), limit)


def event(group_id=101, user_id=202, message_id=303, message=None, self_id=999):
    return {
        "post_type": "message",
        "message_type": "group",
        "group_id": group_id,
        "user_id": user_id,
        "self_id": self_id,
        "message_id": message_id,
        "time": FIXED_NOW.timestamp(),
        "sender": {"nickname": "测试者"},
        "message": message if message is not None else [{"type": "text", "data": {"text": "你好"}}],
    }


def test_config_formats_and_invalid_or_disabled_fail_closed(tmp_path):
    assert config(tmp_path / "a", "jsonl").formats == ("jsonl",)
    assert config(tmp_path / "b", "txt").formats == ("txt",)
    assert config(tmp_path / "c", "both").formats == ("jsonl", "txt")
    assert not chat_archive.config_from_values("false", "jsonl", str(tmp_path / "d"), "12000").enabled
    assert not chat_archive.config_from_values("true", "bad", str(tmp_path / "d"), "12000").enabled
    assert not chat_archive.config_from_values("true", "jsonl", "relative", "12000").enabled
    assert not chat_archive.config_from_values("true", "jsonl", str(tmp_path / "d"), "12001").enabled
    assert not chat_archive.config_from_values("true", "jsonl", str(tmp_path / "d"), "9" * 10000).enabled


def test_index_waits_for_paired_archive_rollback(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from qq_hermes_bridge import history_query

    archive = chat_archive.ChatArchive(config(tmp_path / 'archive'))
    assert archive.archive_inbound(event()) == 'stored'
    index = history_query.HistoryIndex(archive.config, 101)
    assert index.update()['indexed_messages'] == 1
    pending, release, scanning = (threading.Event() for _ in range(3))
    append, paths = chat_archive._append_one, index._paths

    def fail_txt(path, raw):
        if path.suffix == '.txt':
            pending.set()
            assert release.wait(5)
            raise OSError('write failed')
        return append(path, raw)

    def begin_scan():
        scanning.set()
        return paths()

    monkeypatch.setattr(chat_archive, '_append_one', fail_txt)
    monkeypatch.setattr(index, '_paths', begin_scan)
    with ThreadPoolExecutor(2) as pool:
        writer = pool.submit(archive.archive_inbound, event(message_id=304))
        assert pending.wait(5)
        reader = pool.submit(index.update)
        try:
            assert scanning.wait(5)
            with pytest.raises(TimeoutError):
                reader.result(timeout=0.1)
        finally:
            release.set()
        assert writer.result() == 'error'
        assert reader.result()['indexed_messages'] == 1


def test_config_expanduser_failure_and_direct_relative_or_hostile_root_fail_closed(tmp_path, monkeypatch):
    real_expanduser = chat_archive.Path.expanduser
    monkeypatch.setattr(chat_archive.Path, "expanduser", lambda _self: (_ for _ in ()).throw(RuntimeError("private home")))
    assert not chat_archive.config_from_values("true", "jsonl", "~/archive", "12000").enabled
    monkeypatch.setattr(chat_archive.Path, "expanduser", real_expanduser)
    relative = chat_archive.ArchiveConfig(True, ("jsonl",), Path("relative"), 100)
    assert not chat_archive.ChatArchive(relative).config.enabled

    class HostileRoot:
        def is_absolute(self):
            raise AssertionError("root hook called")

    hostile = chat_archive.ArchiveConfig(True, ("jsonl",), HostileRoot(), 100)
    assert not chat_archive.ChatArchive(hostile).config.enabled


def test_normalization_rendering_and_txt_escaping_exclude_media_data():
    message = [
        {"type": "text", "data": {"text": "第一行\n第二行|x\\y"}},
        {"type": "image", "data": {"url": "https://private.invalid/image", "file": "private-file"}},
        {"type": "reply", "data": {"id": "private-id"}},
    ]
    record = chat_archive.inbound_record(event(message=message), max_text_chars=12000, now_fn=lambda: FIXED_NOW)
    assert record is not None
    payload = json.loads(chat_archive.render_jsonl(record))
    txt = chat_archive.render_txt(record).decode("utf-8")
    assert payload["direction"] == "inbound"
    assert payload["segment_types"] == ["text", "image", "reply"]
    assert payload["text"] == "第一行\n第二行|x\\y[图片][回复]"
    assert "private.invalid" not in repr(payload)
    assert "private-file" not in repr(payload)
    assert txt == "[2026-07-22 21:14:15] [收到] [群:101] 测试者(202): 第一行\\n第二行\\|x\\\\y[图片][回复]\n"


def test_string_cq_media_becomes_placeholder_without_url():
    text, types = chat_archive.normalize_message("看[CQ:image,file=https://private.invalid/x]这个[CQ:face,id=1]", 100)
    assert text == "看[图片]这个[表情]"
    assert types == ("text", "image", "face")
    assert "private.invalid" not in text


def test_text_segment_embedded_cq_is_sanitized_and_types_merge_once():
    message = [{"type": "text", "data": {"text": "看[CQ:image,file=https://private.invalid/x]图"}}]
    text, types = chat_archive.normalize_message(message, 100)
    assert text == "看[图片]图"
    assert types == ("text", "image")
    assert "private.invalid" not in text


def test_mixed_embedded_cq_and_outer_segments_stay_bounded_and_private(tmp_path):
    embedded = "".join(f"[CQ:image,file=https://private.invalid/{index}]" for index in range(40))
    message = [
        {"type": "text", "data": {"text": embedded}},
        *({"type": "face", "data": {"id": f"private-{index}"}} for index in range(31)),
    ]
    text, types = chat_archive.normalize_message(message, 12000)
    assert len(types) == chat_archive.MAX_SEGMENTS
    assert "private.invalid" not in text
    assert "private-" not in text
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event(message=message)) == "stored"
    payload = json.loads((root / "101" / "2026-07" / "2026-07-22.jsonl").read_text(encoding="utf-8"))
    assert len(payload["segment_types"]) == chat_archive.MAX_SEGMENTS
    assert "private.invalid" not in payload["text"]


def test_hostile_containers_do_not_invoke_conversion_hooks(tmp_path):
    class Hostile:
        def __str__(self):
            raise AssertionError("conversion hook called")

        def __getattr__(self, _name):
            raise AssertionError("attribute hook called")

    class DictSubclass(dict):
        def get(self, *_args, **_kwargs):
            raise AssertionError("mapping hook called")

    assert chat_archive.inbound_record(DictSubclass(), max_text_chars=100, now_fn=lambda: FIXED_NOW) is None
    assert chat_archive.normalize_message([Hostile(), DictSubclass(type="text")], 100) == ("", ())
    assert chat_archive.outbound_message_id(DictSubclass()) == ""
    service = chat_archive.ChatArchive(config(tmp_path / "archive"), now_fn=lambda: FIXED_NOW)
    assert service.archive_outbound(101, 202, Hostile(), {}) == "skipped"


def test_bounded_fields_and_outbound_message_id():
    long_text = "x" * 500
    record = chat_archive.inbound_record(
        event(message_id="m" * 100, message=[{"type": "text", "data": {"text": long_text}}]),
        max_text_chars=12,
        now_fn=lambda: FIXED_NOW,
    )
    assert record is not None
    assert len(record.text) == 12
    assert len(record.message_id) == 64
    assert chat_archive.outbound_message_id({"data": {"message_id": 88}}) == "88"


def test_timestamp_converts_aware_nonlocal_time_before_month_routing(tmp_path):
    nonlocal_now = datetime(2026, 7, 31, 10, 30, tzinfo=timezone(timedelta(hours=-10)))
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: nonlocal_now)
    assert service.archive_outbound(101, 999, "跨月", {}) == "stored"
    assert (root / "101" / "2026-08" / "2026-08-01.jsonl").is_file()
    payload = json.loads((root / "101" / "2026-08" / "2026-08-01.jsonl").read_text(encoding="utf-8"))
    assert payload["ts"].endswith("+08:00")


@pytest.mark.parametrize(
    ("month", "day"),
    [
        ("2026-13", "2026-07-22"),
        ("2026-06", "2026-07-22"),
        ("2026-07", "2026-07-21"),
        ("2026-07", "2026-02-30"),
    ],
)
def test_record_validation_rejects_impossible_or_timestamp_mismatched_date(month, day):
    record = chat_archive.ArchiveRecord(
        "2026-07-22T21:14:15+08:00", month, day, "inbound", 101, 202, "1", "测试者", "你好", ("text",)
    )
    with pytest.raises(ValueError):
        chat_archive.render_jsonl(record)


def test_record_day_is_routing_only_and_not_added_to_json_schema():
    record = chat_archive.inbound_record(event(), max_text_chars=12000, now_fn=lambda: FIXED_NOW)
    assert record is not None and record.day == "2026-07-22"
    assert "day" not in json.loads(chat_archive.render_jsonl(record))


def test_group_month_layout_permissions_and_isolation(tmp_path):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event(group_id=101)) == "stored"
    assert service.archive_inbound(event(group_id=202, message_id=304)) == "stored"
    july = root / "101" / "2026-07"
    assert (july / "2026-07-22.jsonl").is_file()
    assert (july / "2026-07-22.txt").is_file()
    assert (root / "202" / "2026-07" / "2026-07-22.jsonl").is_file()
    assert stat.S_IMODE(root.stat().st_mode) == 0o700
    assert stat.S_IMODE(july.stat().st_mode) == 0o700
    assert stat.S_IMODE((july / "2026-07-22.jsonl").stat().st_mode) == 0o600
    august = chat_archive.ChatArchive(config(root), now_fn=lambda: datetime(2026, 8, 1, tzinfo=timezone.utc))
    assert august.archive_outbound(101, 999, "回复", {"data": {"message_id": 1}}) == "stored"
    assert (root / "101" / "2026-08" / "2026-08-01.jsonl").is_file()


@pytest.mark.parametrize("unsafe_kind", ["root_symlink", "file_symlink", "file_hardlink", "file_fifo", "writable_root", "wrong_owner"])
def test_unsafe_paths_are_rejected(tmp_path, monkeypatch, unsafe_kind):
    root = tmp_path / "archive"
    month = root / "101" / "2026-07"
    if unsafe_kind == "root_symlink":
        real = tmp_path / "real"
        real.mkdir()
        root.symlink_to(real, target_is_directory=True)
    else:
        month.mkdir(parents=True, mode=0o700)
        root.chmod(0o700)
        (root / "101").chmod(0o700)
        month.chmod(0o700)
        target = month / "2026-07-22.jsonl"
        if unsafe_kind == "file_symlink":
            source = tmp_path / "source"
            source.write_text("safe", encoding="utf-8")
            target.symlink_to(source)
        elif unsafe_kind == "file_hardlink":
            source = tmp_path / "source"
            source.write_text("safe", encoding="utf-8")
            os.link(source, target)
        elif unsafe_kind == "file_fifo":
            os.mkfifo(target)
        elif unsafe_kind == "writable_root":
            root.chmod(0o722)
        elif unsafe_kind == "wrong_owner":
            monkeypatch.setattr(chat_archive.os, "geteuid", lambda: os.geteuid() + 1)
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event()) == "error"


def test_partial_write_failure_restores_previous_bytes(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event()) == "stored"
    target = root / "101" / "2026-07" / "2026-07-22.jsonl"
    previous = target.read_bytes()
    real_write = chat_archive.os.write
    calls = 0

    def partial_then_fail(descriptor, data):
        nonlocal calls
        calls += 1
        if calls == 1:
            return real_write(descriptor, data[: max(1, len(data) // 2)])
        raise OSError("synthetic private failure")

    monkeypatch.setattr(chat_archive.os, "write", partial_then_fail)
    assert service.archive_inbound(event(message_id=304, message=[{"type": "text", "data": {"text": "candidate-private"}}])) == "error"
    assert target.read_bytes() == previous


def test_partial_write_failure_removes_same_inode_new_file(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    real_write = chat_archive.os.write
    calls = 0

    def partial_then_fail(descriptor, data):
        nonlocal calls
        calls += 1
        if calls == 1:
            return real_write(descriptor, data[:1])
        raise OSError("synthetic")

    monkeypatch.setattr(chat_archive.os, "write", partial_then_fail)
    assert service.archive_inbound(event()) == "error"
    assert not (root / "101" / "2026-07" / "2026-07-22.jsonl").exists()


def test_both_format_second_write_failure_rolls_back_first_file(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "both"), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event()) == "stored"
    month = root / "101" / "2026-07"
    jsonl = month / "2026-07-22.jsonl"
    txt = month / "2026-07-22.txt"
    previous_jsonl = jsonl.read_bytes()
    previous_txt = txt.read_bytes()
    real_append = chat_archive._append_one

    def fail_txt(path, raw):
        if path.name == "2026-07-22.txt":
            raise OSError("synthetic second format failure")
        return real_append(path, raw)

    monkeypatch.setattr(chat_archive, "_append_one", fail_txt)
    assert service.archive_inbound(event(message_id=304)) == "error"
    assert jsonl.read_bytes() == previous_jsonl
    assert txt.read_bytes() == previous_txt


def test_existing_file_lstat_open_swap_is_rejected_without_touching_replacement(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event()) == "stored"
    target = root / "101" / "2026-07" / "2026-07-22.jsonl"
    replacement = tmp_path / "replacement"
    replacement_bytes = b"replacement-private-bytes"
    replacement.write_bytes(replacement_bytes)
    real_open = chat_archive.os.open
    swapped = False

    def swap_before_open(path, flags, mode=0o777):
        nonlocal swapped
        if Path(path) == target and not swapped:
            swapped = True
            os.replace(replacement, target)
        return real_open(path, flags, mode)

    monkeypatch.setattr(chat_archive.os, "open", swap_before_open)
    assert service.archive_inbound(event(message_id=304)) == "error"
    assert target.read_bytes() == replacement_bytes


def test_rollback_inode_swap_does_not_truncate_replacement(tmp_path, monkeypatch):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "both"), now_fn=lambda: FIXED_NOW)
    assert service.archive_inbound(event()) == "stored"
    month = root / "101" / "2026-07"
    jsonl = month / "2026-07-22.jsonl"
    txt = month / "2026-07-22.txt"
    previous_txt = txt.read_bytes()
    replacement = tmp_path / "replacement"
    replacement_bytes = b"replacement-must-survive"
    real_append = chat_archive._append_one

    def swap_then_fail(path, raw):
        if path.name == "2026-07-22.txt":
            replacement.write_bytes(replacement_bytes)
            os.replace(replacement, jsonl)
            raise OSError("synthetic")
        return real_append(path, raw)

    monkeypatch.setattr(chat_archive, "_append_one", swap_then_fail)
    assert service.archive_inbound(event(message_id=304)) == "error"
    assert jsonl.read_bytes() == replacement_bytes
    assert txt.read_bytes() == previous_txt


def test_concurrent_appends_produce_complete_json_lines(tmp_path):
    root = tmp_path / "archive"
    service = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    statuses = []

    def append(index):
        statuses.append(service.archive_inbound(event(user_id=300 + index, message_id=400 + index)))

    threads = [threading.Thread(target=append, args=(index,)) for index in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    lines = (root / "101" / "2026-07" / "2026-07-22.jsonl").read_text(encoding="utf-8").splitlines()
    assert statuses == ["stored"] * 20
    assert len(lines) == 20
    assert all(type(json.loads(line)) is dict for line in lines)


def test_disabled_service_has_no_side_effect(tmp_path):
    service = chat_archive.ChatArchive(chat_archive.ArchiveConfig())
    assert service.archive_inbound(event()) == "disabled"
    assert not (tmp_path / "archive").exists()


def test_shared_pytest_config_disables_runtime_archive_before_bridge_import(tmp_path, monkeypatch):
    root = tmp_path / "must-not-exist"
    monkeypatch.setenv("CHAT_ARCHIVE_ROOT", str(root))

    bridge = load_bridge_module()

    assert os.environ["CHAT_ARCHIVE_ENABLED"] == "false"
    assert bridge.CHAT_ARCHIVE_CONFIG == chat_archive.ArchiveConfig()
    assert bridge.archive_inbound_event(event()) == "disabled"
    assert not root.exists()


def test_runtime_inbound_dedupe_allowlist_and_self_echo(tmp_path):
    bridge = load_bridge_module()
    root = tmp_path / "archive"
    bridge.CHAT_ARCHIVE_SERVICE = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    bridge.ALLOWED_GROUP_IDS = {101}
    bridge.BOT_QQ = "999"
    bridge._processed_event_keys.clear()
    bridge._processed_event_key_set.clear()

    class Request:
        def __init__(self, value):
            self.value = value

        async def json(self):
            return self.value

    accepted = event(group_id=101, user_id=202, message_id=1)
    asyncio.run(bridge.onebot_event(Request(accepted)))
    asyncio.run(bridge.onebot_event(Request(accepted)))
    asyncio.run(bridge.onebot_event(Request(event(group_id=202, message_id=2))))
    asyncio.run(bridge.onebot_event(Request(event(group_id=101, user_id=999, message_id=3))))
    lines = (root / "101" / "2026-07" / "2026-07-22.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["message_id"] == "1"


def test_runtime_archives_only_successful_unsuppressed_outbound(tmp_path, monkeypatch):
    bridge = load_bridge_module()
    monkeypatch.setattr(bridge, "ONEBOT_REVERSE_WS_ENABLED", False)
    root = tmp_path / "archive"
    bridge.CHAT_ARCHIVE_SERVICE = chat_archive.ChatArchive(config(root, "jsonl"), now_fn=lambda: FIXED_NOW)
    bridge.BOT_QQ = "999"
    replies = [
        {"status": "ok", "retcode": 0, "data": {"message_id": 10}},
        {"status": "failed", "retcode": 1},
    ]

    async def fake_send(*_args, **_kwargs):
        return replies.pop(0)

    monkeypatch.setattr(bridge.outbound, "send_group_msg", fake_send)
    asyncio.run(bridge.send_group_msg(101, "成功消息"))
    asyncio.run(bridge.send_group_msg(101, "失败消息"))
    bridge._recent_outbound_by_group.clear()
    bridge.remember_successful_outbound(101, "重复消息")
    result, suppressed = asyncio.run(bridge.send_group_msg_once(101, "重复消息"))
    assert suppressed is True and result.get("suppressed")
    lines = (root / "101" / "2026-07" / "2026-07-22.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["message_id"] == "10"


def test_runtime_archive_failure_log_is_fixed_and_content_free(monkeypatch):
    bridge = load_bridge_module()
    logs = []

    class FailingArchive:
        def archive_inbound(self, *_args, **_kwargs):
            raise RuntimeError("private-name private-path private-text")

    bridge.CHAT_ARCHIVE_SERVICE = FailingArchive()
    monkeypatch.setattr(bridge, "log", logs.append)
    assert bridge.archive_inbound_event(event()) == "error"
    assert logs == [{"type": "chat_archive_error", "reason": "archive_unavailable"}]
    assert "private" not in repr(logs)
