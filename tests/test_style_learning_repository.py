import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from qq_hermes_bridge.style_learning import (
    FeatureObservation,
    SQLiteStyleProfileRepository,
    StyleLearningPolicy,
    TokenControl,
)


def _key(number: int) -> str:
    return f"{number:032x}"[-32:]


def _observation(value="short"):
    return FeatureObservation(
        features=(("message_length", value), ("formality", "casual")),
        discourse_tokens=("笑死",),
    )


def _policy(**overrides):
    values = dict(
        min_samples=3,
        min_distinct_speakers=3,
        confidence_threshold=0.5,
        half_life_days=10,
        max_sample_count=20,
        max_speakers_per_signal=4,
        max_profile_signals=12,
    )
    values.update(overrides)
    return StyleLearningPolicy(**values)


def test_schema_rows_store_no_raw_messages_or_group_identifiers(tmp_path):
    group_dir = tmp_path / "private-group"
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    raw = "兄弟们 笑死 这条完整原话不能落库"
    assert repository.observe(_observation(), speaker_key=_key(1), now=1000).status == "stored"
    database = group_dir / "style_profile.sqlite3"
    dump = "\n".join(sqlite3.connect(database).iterdump())
    assert raw not in dump
    assert "975688631" not in dump
    assert "完整原话" not in dump
    assert "raw_message" not in dump
    assert "sample_text" not in dump
    assert "message_text" not in dump


def test_distinct_speaker_gate_single_speaker_repetition_and_decay(tmp_path):
    repository = SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy())
    for index in range(8):
        repository.observe(_observation(), speaker_key=_key(1), now=1000 + index)
    signal = next(item for item in repository.load_profile(now=1008).signals if item.name == "message_length")
    assert signal.sample_count == 8
    assert signal.distinct_speaker_count == 1
    assert signal.qualified is False

    repository.observe(_observation(), speaker_key=_key(2), now=1009)
    repository.observe(_observation(), speaker_key=_key(3), now=1010)
    fresh = next(item for item in repository.load_profile(now=1010).signals if item.name == "message_length")
    stale = next(item for item in repository.load_profile(now=1010 + 100 * 86400).signals if item.name == "message_length")
    assert fresh.qualified is True
    assert stale.decay < fresh.decay
    assert stale.confidence < fresh.confidence
    assert stale.qualified is False


def test_counts_speakers_and_profile_are_capped(tmp_path):
    repository = SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy(max_sample_count=100, max_speakers_per_signal=4))
    for index in range(200):
        repository.observe(_observation(), speaker_key=_key(index + 1), now=1000 + index)
    signal = next(item for item in repository.load_profile(now=1200).signals if item.name == "message_length")
    assert signal.sample_count == 100
    assert signal.distinct_speaker_count == 4
    assert repository.diagnostics(now=1200).speaker_key_count <= 12


def test_token_allow_deny_and_pin_precedence(tmp_path):
    repository = SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy(min_samples=20))
    repository.observe(_observation(), speaker_key=_key(1), now=1000)
    token = next(item for item in repository.load_profile(now=1000).signals if item.name == "discourse_token")
    assert token.qualified is False
    assert repository.set_token_control(TokenControl("discourse", "笑死", enabled=True, pinned=True), now=1001)
    pinned = next(item for item in repository.load_profile(now=1001).signals if item.name == "discourse_token")
    assert pinned.pinned is True and pinned.qualified is True
    assert repository.set_token_control(TokenControl("discourse", "笑死", enabled=False, pinned=True), now=1002)
    denied = next(item for item in repository.load_profile(now=1002).signals if item.name == "discourse_token")
    assert denied.enabled is False and denied.qualified is False
    with pytest.raises(ValueError):
        TokenControl("discourse", "未经批准", enabled=True, pinned=True)


def test_one_dominant_speaker_cannot_supply_the_group_sample_gate(tmp_path):
    repository = SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy(min_samples=12, min_distinct_speakers=3))
    for index in range(20):
        repository.observe(_observation(), speaker_key=_key(1), now=1000 + index)
    repository.observe(_observation(), speaker_key=_key(2), now=1021)
    repository.observe(_observation(), speaker_key=_key(3), now=1022)
    dominated = next(item for item in repository.load_profile(now=1022).signals if item.name == "message_length")
    assert dominated.sample_count == 22
    assert dominated.distinct_speaker_count == 3
    assert dominated.qualified is False
    for speaker in (2, 3):
        for offset in range(3):
            repository.observe(_observation(), speaker_key=_key(speaker), now=1030 + offset)
    balanced = next(item for item in repository.load_profile(now=1040).signals if item.name == "message_length")
    assert balanced.qualified is True


def test_concurrent_transactional_updates_are_not_lost(tmp_path):
    repository = SQLiteStyleProfileRepository(tmp_path / "g", policy=_policy(max_sample_count=1000))
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(
            lambda index: repository.observe(_observation(), speaker_key=_key(index % 8 + 1), now=1000 + index),
            range(80),
        ))
    assert all(result.status == "stored" for result in results)
    signal = next(item for item in repository.load_profile(now=1100).signals if item.name == "message_length")
    assert signal.sample_count == 80
    assert signal.distinct_speaker_count == 4


def test_transaction_rolls_back_when_one_signal_write_fails(tmp_path):
    class BrokenRepository(SQLiteStyleProfileRepository):
        def _upsert_speaker(self, connection, name, value, speaker_key, now):
            if name == "formality":
                raise RuntimeError("content must not escape")
            return super()._upsert_speaker(connection, name, value, speaker_key, now)

    repository = BrokenRepository(tmp_path / "g", policy=_policy())
    assert repository.observe(_observation(), speaker_key=_key(1), now=1000).status == "error"
    assert repository.load_profile(now=1000).observed_count == 0


def test_legacy_migration_is_idempotent_low_confidence_and_keeps_backup(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    legacy = group_dir / "self_learning.json"
    legacy.write_text(json.dumps({
        "version": 1,
        "group_id": 998877665544,
        "samples": [
            {"ts": 1000, "text": "笑死 这也太离谱了"},
            {"ts": 1001, "text": "好家伙 好耶 这个 API bug 真的有点离谱", "admin_strengthened": True},
            {"ts": 1001, "text": "这条被禁用", "disabled": True},
        ],
        "manual_entries": [
            {"ts": 1002, "text": "笑死", "entry_type": "self_learning", "reinforcement": 2},
            {"ts": 1002, "text": "好耶", "entry_type": "self_learning"},
            {"ts": 1002, "text": "行吧", "entry_type": "self_learning", "disabled": True},
            {"ts": 1003, "text": "遇到求助先给结论", "entry_type": "prompt_guidance"},
        ],
    }, ensure_ascii=False), encoding="utf-8")
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy(max_profile_signals=24))
    first = repository.migrate_legacy_json(legacy)
    second = repository.migrate_legacy_json(legacy)
    assert first.status == "migrated" and first.backup_created is True
    assert second.status == "already_migrated"
    profile = repository.load_profile(now=1004)
    length = next(item for item in profile.signals if item.name == "message_length" and item.value == "short")
    token = next(item for item in profile.signals if item.name == "discourse_token" and item.value == "笑死")
    strengthened_token = next(item for item in profile.signals if item.name == "discourse_token" and item.value == "好家伙")
    strengthened_humor = next(item for item in profile.signals if item.name == "humor" and item.value == "present")
    manual = next(item for item in profile.signals if item.name == "discourse_token" and item.value == "好耶")
    disabled = next(item for item in profile.signals if item.name == "discourse_token" and item.value == "行吧")
    assert length.source == "legacy" and length.distinct_speaker_count == 0 and length.qualified is False
    assert token.pinned is True and token.qualified is True
    assert strengthened_token.pinned is True and strengthened_token.qualified is True
    assert strengthened_humor.pinned is True and strengthened_humor.qualified is True
    assert manual.pinned is False and manual.qualified is True
    assert disabled.enabled is False and disabled.qualified is False
    database_bytes = (group_dir / "style_profile.sqlite3").read_bytes()
    assert "遇到求助先给结论".encode() not in database_bytes
    assert "这个 API bug 真的有点离谱".encode() not in database_bytes
    assert (group_dir / "self_learning.v1.json.bak").exists()


def test_corrupt_migration_backup_reset_and_diagnostics_are_safe(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    legacy = group_dir / "self_learning.json"
    legacy.write_text("{not-json", encoding="utf-8")
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    result = repository.migrate_legacy_json(legacy)
    assert result.status == "corrupt" and result.backup_created is True
    assert (group_dir / "self_learning.v1.json.bak").exists()
    diagnostics = repository.diagnostics()
    assert diagnostics.migration_status == "corrupt"
    assert "not-json" not in repr(diagnostics)
    repository.observe(_observation(), speaker_key=_key(1), now=1000)
    assert repository.backup() is True
    assert (group_dir / "style_profile.sqlite3.bak").exists()
    assert repository.reset(keep_controls=False) is True
    assert repository.load_profile(now=1000).observed_count == 0


def test_corrupt_sqlite_falls_back_to_neutral_without_content_errors(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    database = group_dir / "style_profile.sqlite3"
    database.write_bytes(b"RAW_PRIVATE_CORRUPTION")
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    assert repository.load_profile().observed_count == 0
    assert repository.observe(_observation(), speaker_key=_key(1)).status == "error"
    assert repository.diagnostics().healthy is False
    assert "RAW_PRIVATE_CORRUPTION" not in repr(repository.diagnostics())


def test_legacy_migration_refuses_unsafe_backup_target(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    legacy = group_dir / "self_learning.json"
    legacy.write_text(json.dumps({"samples": [{"text": "笑死 好离谱"}]}), encoding="utf-8")
    victim = tmp_path / "victim"
    victim.write_text("keep", encoding="utf-8")
    (group_dir / "self_learning.v1.json.bak").symlink_to(victim)
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    assert repository.migrate_legacy_json(legacy).status == "error"
    assert victim.read_text(encoding="utf-8") == "keep"
    assert not (group_dir / "style_profile.sqlite3").exists()


def test_legacy_migration_rejects_symlinked_parent_before_copying_raw_data(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    legacy = real / "self_learning.json"
    legacy.write_text(json.dumps({"samples": [{"text": "笑死 好离谱"}]}), encoding="utf-8")
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    repository = SQLiteStyleProfileRepository(linked, policy=_policy())
    assert repository.migrate_legacy_json(linked / "self_learning.json").status == "error"
    assert not (real / "self_learning.v1.json.bak").exists()


def test_schema_version_and_symlink_storage_fail_closed(tmp_path):
    group_dir = tmp_path / "g"
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    repository.load_profile()
    database = group_dir / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        connection.execute("UPDATE schema_meta SET value='999' WHERE key='schema_version'")
    assert repository.observe(_observation(), speaker_key=_key(1)).status == "error"

    real = tmp_path / "real"
    real.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    unsafe = SQLiteStyleProfileRepository(linked, policy=_policy())
    assert unsafe.observe(_observation(), speaker_key=_key(1)).status == "error"
    assert not (real / "style_profile.sqlite3").exists()

    base = tmp_path / "base"
    base.mkdir()
    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(base, target_is_directory=True)
    parent_unsafe = SQLiteStyleProfileRepository(linked_parent / "g", policy=_policy())
    assert parent_unsafe.observe(_observation(), speaker_key=_key(1)).status == "error"


def test_empty_schema_version_zero_is_migrated_to_current(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    database = group_dir / "style_profile.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        connection.execute("INSERT INTO schema_meta(key, value) VALUES('schema_version', '0')")
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    assert repository.observe(_observation(), speaker_key=_key(1), now=1000).status == "stored"
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone()[0] == "2"
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2


def test_database_sidecar_symlink_and_backup_source_alias_fail_closed(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    victim = tmp_path / "victim"
    victim.write_text("do not touch", encoding="utf-8")
    (group_dir / "style_profile.sqlite3-wal").symlink_to(victim)
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    assert repository.observe(_observation(), speaker_key=_key(1)).status == "error"
    assert victim.read_text(encoding="utf-8") == "do not touch"
    (group_dir / "style_profile.sqlite3-wal").unlink()
    repository.load_profile()
    assert repository.backup(group_dir / "style_profile.sqlite3") is False


def test_incremental_legacy_admin_sync_never_reimports_automatic_samples(tmp_path):
    group_dir = tmp_path / "g"
    group_dir.mkdir()
    legacy = group_dir / "self_learning.json"
    payload = {
        "version": 1,
        "samples": [{"ts": 1000, "text": "笑死 这也太离谱了"}],
        "manual_entries": [{"ts": 1001, "text": "笑死", "entry_type": "self_learning"}],
    }
    legacy.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    repository = SQLiteStyleProfileRepository(group_dir, policy=_policy())
    assert repository.migrate_legacy_json(legacy).status == "migrated"
    before = next(item for item in repository.load_profile(now=1002).signals if item.name == "message_length")
    payload["manual_entries"][0]["reinforcement"] = 2
    legacy.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    assert repository.migrate_legacy_json(legacy).status == "migrated"
    after = next(item for item in repository.load_profile(now=1002).signals if item.name == "message_length")
    token = next(item for item in repository.load_profile(now=1002).signals if item.name == "discourse_token")
    assert after.sample_count == before.sample_count == 1
    assert token.pinned is True

    payload["manual_entries"] = []
    legacy.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    assert repository.migrate_legacy_json(legacy).status == "migrated"
    token = next(item for item in repository.load_profile(now=1002).signals if item.name == "discourse_token")
    assert token.enabled is False and token.qualified is False


def test_legacy_migration_rolls_back_all_aggregate_writes_on_failure(tmp_path):
    class BrokenMigration(SQLiteStyleProfileRepository):
        def _upsert_signal(self, connection, name, value, now, source):
            if name == "formality":
                raise RuntimeError("raw content must not escape")
            return super()._upsert_signal(connection, name, value, now, source)

    group_dir = tmp_path / "g"
    group_dir.mkdir()
    legacy = group_dir / "self_learning.json"
    legacy.write_text(json.dumps({"samples": [{"ts": 1000, "text": "笑死 好离谱"}]}), encoding="utf-8")
    repository = BrokenMigration(group_dir, policy=_policy())
    assert repository.migrate_legacy_json(legacy).status == "error"
    with sqlite3.connect(group_dir / "style_profile.sqlite3") as connection:
        assert connection.execute("SELECT COUNT(*) FROM aggregate_signals").fetchone()[0] == 0
        assert connection.execute("SELECT value FROM schema_meta WHERE key='legacy_samples_imported'").fetchone() is None
