"""Uniform capabilities with group-local data, using invented groups only."""
import asyncio

from test_all_group_admission import bridge, event


def test_identity_ignores_stale_group_controls(bridge, monkeypatch):
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_ENABLED", True)
    monkeypatch.setattr(bridge, "SPEAKER_IDENTITY_PROMPT_GROUP_IDS", frozenset({123}))
    assert bridge.speaker_identity_context_for_prompt(456) is not None
    assert bridge._phase9_group_id(456) == 456


def test_new_group_discovery_ignores_old_admission_switch(bridge, monkeypatch):
    monkeypatch.setattr(bridge, "GROUP_ALLOW_ALL", False)
    asyncio.run(bridge.initialize_discovered_group(event(456)))
    assert 456 in bridge.ALLOWED_GROUP_IDS
    assert bridge.is_allowed_group(event(456))
    assert not bridge.is_allowed_group(event(456, "private"))
