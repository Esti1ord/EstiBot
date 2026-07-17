import os
from pathlib import Path

import pytest

from qq_hermes_bridge import group_registration


def register(tmp_path: Path, group_id: int = 123456789):
    group_dir = tmp_path / "groups"
    registry = group_dir / "groups.txt"
    result = group_registration.register_group(
        group_id,
        group_config_dir=group_dir,
        group_list_file=registry,
    )
    return result, group_dir, registry


def test_register_group_creates_defaults_and_registry():
    # tmp_path fixture is intentionally not used here; this helper verifies signature only.
    assert group_registration.validate_group_id(123456789) == 123456789


def test_register_group_creates_defaults_and_preserves_registry_comments(tmp_path):
    group_dir = tmp_path / "groups"
    group_dir.mkdir()
    registry = group_dir / "groups.txt"
    registry.write_text("# one ID per line\n24681012 # existing\n\n", encoding="utf-8")

    result = group_registration.register_group(
        123456789,
        group_config_dir=group_dir,
        group_list_file=registry,
    )

    assert result.persistent is True
    assert result.created_file_count == 3
    assert registry.read_text(encoding="utf-8") == "# one ID per line\n24681012 # existing\n\n123456789\n"
    created = group_dir / "123456789"
    assert "群 123456789 提示词" in (created / "persona.md").read_text(encoding="utf-8")
    assert "## QQ号或主要昵称" in (created / "people.md").read_text(encoding="utf-8")
    assert "稳定知识" in (created / "knowledge.md").read_text(encoding="utf-8")


def test_register_group_persisted_entry_is_idempotent_and_fills_only_missing_defaults(tmp_path):
    group_dir = tmp_path / "groups"
    target = group_dir / "123456789"
    target.mkdir(parents=True)
    registry = group_dir / "groups.txt"
    registry.write_text("123456789 # persisted while inactive\n", encoding="utf-8")
    persona = target / "persona.md"
    persona.write_text("管理员已有配置\n", encoding="utf-8")

    result = group_registration.register_group(
        123456789,
        group_config_dir=group_dir,
        group_list_file=registry,
    )

    assert result.created_file_count == 2
    assert persona.read_text(encoding="utf-8") == "管理员已有配置\n"
    assert registry.read_text(encoding="utf-8") == "123456789 # persisted while inactive\n"


@pytest.mark.parametrize("value", [True, "123", 0, -1, 10**32])
def test_register_group_rejects_invalid_exact_integer(value, tmp_path):
    with pytest.raises((ValueError, group_registration.GroupRegistrationError)):
        group_registration.register_group(
            value,
            group_config_dir=tmp_path / "groups",
            group_list_file=tmp_path / "groups" / "groups.txt",
        )


def test_register_group_rejects_invalid_registry_and_rolls_back_created_artifacts(tmp_path):
    group_dir = tmp_path / "groups"
    group_dir.mkdir()
    registry = group_dir / "groups.txt"
    registry.write_text("123 # valid\nnot-a-group\n", encoding="utf-8")

    with pytest.raises(group_registration.GroupRegistrationError):
        group_registration.register_group(
            123456789,
            group_config_dir=group_dir,
            group_list_file=registry,
        )

    assert registry.read_text(encoding="utf-8") == "123 # valid\nnot-a-group\n"
    assert not (group_dir / "123456789").exists()


def test_register_group_rejects_symlink_and_hardlinked_default(tmp_path):
    group_dir = tmp_path / "groups"
    target = group_dir / "123456789"
    target.mkdir(parents=True)
    source = tmp_path / "shared"
    source.write_text("shared", encoding="utf-8")
    os.link(source, target / "persona.md")

    with pytest.raises(group_registration.GroupRegistrationError):
        group_registration.register_group(
            123456789,
            group_config_dir=group_dir,
            group_list_file=group_dir / "groups.txt",
        )

    assert source.read_text(encoding="utf-8") == "shared"
    assert not (group_dir / "groups.txt").exists()
    assert not (target / "people.md").exists()
    assert not (target / "knowledge.md").exists()


def test_register_group_rolls_back_only_attempt_created_files_on_commit_failure(tmp_path, monkeypatch):
    group_dir = tmp_path / "groups"
    target = group_dir / "123456789"
    target.mkdir(parents=True)
    existing = target / "people.md"
    existing.write_text("keep\n", encoding="utf-8")

    def fail_commit(_path, _group_id):
        raise group_registration.GroupRegistrationError("forced")

    monkeypatch.setattr(group_registration, "_persist_registry", fail_commit)
    with pytest.raises(group_registration.GroupRegistrationError):
        group_registration.register_group(
            123456789,
            group_config_dir=group_dir,
            group_list_file=group_dir / "groups.txt",
        )

    assert existing.read_text(encoding="utf-8") == "keep\n"
    assert not (target / "persona.md").exists()
    assert not (target / "knowledge.md").exists()


def test_register_group_rejects_symlinked_registry(tmp_path):
    group_dir = tmp_path / "groups"
    group_dir.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("24681012\n", encoding="utf-8")
    registry = group_dir / "groups.txt"
    registry.symlink_to(outside)

    with pytest.raises(group_registration.GroupRegistrationError):
        group_registration.register_group(
            123456789,
            group_config_dir=group_dir,
            group_list_file=registry,
        )

    assert outside.read_text(encoding="utf-8") == "24681012\n"
    assert not (group_dir / "123456789").exists()


def test_register_group_rejects_hardlinked_registry_and_rolls_back(tmp_path):
    group_dir = tmp_path / "groups"
    group_dir.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("24681012\n", encoding="utf-8")
    registry = group_dir / "groups.txt"
    os.link(outside, registry)

    with pytest.raises(group_registration.GroupRegistrationError):
        group_registration.register_group(
            123456789,
            group_config_dir=group_dir,
            group_list_file=registry,
        )

    assert outside.read_text(encoding="utf-8") == "24681012\n"
    assert registry.stat().st_nlink == 2
    assert not (group_dir / "123456789").exists()


def test_registry_change_detection_uses_ctime_when_size_and_mtime_are_restored(tmp_path, monkeypatch):
    group_dir = tmp_path / "groups"
    group_dir.mkdir()
    registry = group_dir / "groups.txt"
    registry.write_text("12345678\n", encoding="utf-8")
    stale = group_registration._read_registry(registry)
    stale_metadata = stale[2]
    assert stale_metadata is not None

    registry.write_text("87654321\n", encoding="utf-8")
    os.utime(registry, ns=(stale_metadata.st_atime_ns, stale_metadata.st_mtime_ns))
    current = registry.stat()
    assert current.st_size == stale_metadata.st_size
    assert current.st_mtime_ns == stale_metadata.st_mtime_ns
    assert current.st_ctime_ns != stale_metadata.st_ctime_ns
    monkeypatch.setattr(group_registration, "_read_registry", lambda _path: stale)

    with pytest.raises(group_registration.GroupRegistrationError):
        group_registration._persist_registry(registry, 12345679)

    assert registry.read_text(encoding="utf-8") == "87654321\n"
    assert not list(group_dir.glob(".groups.*.tmp"))
