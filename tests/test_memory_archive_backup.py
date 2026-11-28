from qq_hermes_bridge import chat_archive


def _setup_archive(tmp_path):
    config = chat_archive.config_from_values("true", "jsonl", str(tmp_path / "archives"), "12000")
    archive = chat_archive.ChatArchive(config)
    event = {
        "post_type": "message",
        "message_type": "group",
        "group_id": 101,
        "user_id": 222,
        "message_id": "m1",
        "time": 1700000000,
        "sender": {"nickname": "甲"},
        "message": "明天确认键盘",
    }
    assert archive.archive_inbound(event, bot_id="999") == "stored"
    return config


def test_completed_migration_backup_is_not_read_twice_or_rejected(tmp_path):
    config = _setup_archive(tmp_path)
    daily = next((config.root / "101").glob("*/*.jsonl"))
    backup = daily.parent / "messages.pre-daily.jsonl"
    backup.write_bytes(daily.read_bytes())
    backup.chmod(0o600)
    batch = chat_archive.read_group_jsonl_batch(config, 101)
    assert batch.status == "ok" and batch.complete
    assert len(batch.entries) == 1
    assert backup.read_bytes() == daily.read_bytes()


def test_unknown_jsonl_file_still_blocks_unsafe_inventory(tmp_path):
    config = _setup_archive(tmp_path)
    daily = next((config.root / "101").glob("*/*.jsonl"))
    unexpected = daily.parent / "unknown.jsonl"
    unexpected.write_bytes(b"{}\n")
    unexpected.chmod(0o600)
    assert chat_archive.read_group_jsonl_batch(config, 101).status == "unsafe"
