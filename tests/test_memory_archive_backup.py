from qq_hermes_bridge import chat_archive, chat_archive_migration
from test_memory_tools import setup_store, add_turn


def test_completed_migration_backup_is_not_read_twice_or_rejected(tmp_path):
    service, archive, repo, owner = setup_store(tmp_path)
    add_turn(service, archive, repo)
    config = owner.reader._config
    daily = next((config.root / "101").glob("*/*.jsonl"))
    backup = daily.parent / chat_archive_migration.BACKUP_NAME
    backup.write_bytes(daily.read_bytes())
    backup.chmod(0o600)
    batch = chat_archive.read_group_jsonl_batch(config, 101)
    assert batch.status == "ok" and batch.complete
    assert len(batch.entries) == 1
    assert backup.read_bytes() == daily.read_bytes()


def test_unknown_jsonl_file_still_blocks_unsafe_inventory(tmp_path):
    service, archive, repo, owner = setup_store(tmp_path)
    add_turn(service, archive, repo)
    config = owner.reader._config
    daily = next((config.root / "101").glob("*/*.jsonl"))
    unexpected = daily.parent / "unknown.jsonl"
    unexpected.write_bytes(b"{}\n")
    unexpected.chmod(0o600)
    assert chat_archive.read_group_jsonl_batch(config, 101).status == "unsafe"
