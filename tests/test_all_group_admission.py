import asyncio
import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def bridge(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("bridge_all_groups", Path(__file__).resolve().parents[1] / "bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "GROUP_ALLOW_ALL", True)
    monkeypatch.setattr(module, "ALLOWED_GROUP_IDS", {123})
    monkeypatch.setattr(module, "GROUP_CONFIG_DIR", tmp_path / "groups")
    monkeypatch.setattr(module, "GROUP_LIST_FILE", tmp_path / "groups" / "groups.txt")
    monkeypatch.setattr(module, "log", lambda *args, **kwargs: None)
    monkeypatch.setattr(module, "require_inbound_auth", lambda req: None)
    return module


def event(gid=456, kind="group"):
    return {"post_type": "message", "message_type": kind, "group_id": gid}


async def deliver(bridge, payload):
    class Request:
        async def json(self):
            return payload
    return await bridge.onebot_event(Request())


def test_unknown_group_admitted_without_changing_legacy_mode(bridge):
    assert bridge.is_allowed_group(event())
    bridge.GROUP_ALLOW_ALL = False
    assert not bridge.is_allowed_group(event())
    assert bridge.is_allowed_group(event(123))


@pytest.mark.parametrize("gid", [None, "456", True, 0, -1, 10**32, 1.5])
def test_invalid_group_rejected_without_registration(bridge, gid):
    assert not bridge.is_allowed_group(event(gid))
    asyncio.run(bridge.initialize_discovered_group(event(gid)))
    assert bridge.ALLOWED_GROUP_IDS == {123}
    assert not bridge.GROUP_CONFIG_DIR.exists()


@pytest.mark.parametrize("gid", [None, 123, 456])
def test_private_message_ignored_before_any_work(bridge, monkeypatch, gid):
    def forbidden(*args, **kwargs):
        raise AssertionError("private message reached processing")
    monkeypatch.setattr(bridge, "runtime_now", forbidden)
    monkeypatch.setattr(bridge, "initialize_discovered_group", forbidden)
    assert asyncio.run(deliver(bridge, event(gid, "private"))) == {
        "ok": True, "ignored": "not_group_message",
    }
    assert not bridge.GROUP_CONFIG_DIR.exists()


def test_discovery_preserves_files_and_memory_scope(bridge):
    directory = bridge.GROUP_CONFIG_DIR / "456"
    directory.mkdir(parents=True)
    persona = directory / "persona.md"
    persona.write_text("invented custom persona", encoding="utf-8")
    settings = bridge.EPISODIC_MEMORY_SETTINGS

    async def discover():
        await asyncio.gather(*(bridge.initialize_discovered_group(event()) for _ in range(3)))
    asyncio.run(discover())
    assert persona.read_text(encoding="utf-8") == "invented custom persona"
    assert (directory / "people.md").is_file()
    assert (directory / "knowledge.md").is_file()
    assert bridge.GROUP_LIST_FILE.read_text().splitlines().count("456") == 1
    assert bridge.ALLOWED_GROUP_IDS == {123, 456}
    assert bridge.EPISODIC_MEMORY_SETTINGS is settings


def test_registration_failure_does_not_block_admission(bridge, monkeypatch):
    def fail(*args, **kwargs):
        raise bridge.group_registration.GroupRegistrationError("unavailable")
    monkeypatch.setattr(bridge.group_registration, "register_group", fail)
    asyncio.run(bridge.initialize_discovered_group(event()))
    assert bridge.is_allowed_group(event())
    assert 456 in bridge.ALLOWED_GROUP_IDS


def test_process_discovers_before_existing_trigger_pipeline(bridge, monkeypatch):
    class ReachedPipeline(Exception):
        pass
    def reached():
        assert 456 in bridge.ALLOWED_GROUP_IDS
        assert (bridge.GROUP_CONFIG_DIR / "456" / "persona.md").exists()
        raise ReachedPipeline
    monkeypatch.setattr(bridge, "runtime_now", reached)
    with pytest.raises(ReachedPipeline):
        asyncio.run(deliver(bridge, event()))


def test_notice_does_not_initialize_group(bridge):
    notice = {**event(), "post_type": "notice"}
    asyncio.run(bridge.initialize_discovered_group(notice))
    assert bridge.ALLOWED_GROUP_IDS == {123}
