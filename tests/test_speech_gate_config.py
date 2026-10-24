"""Configuration only: no speech routing, provider requests or sending."""
import pytest

from qq_hermes_bridge import config_utils, speech_gate
from test_direct_reply_inflight import load_bridge_module

KEYS = ("SPEECH_GATE_ENABLED", "SPEECH_GATE_ENGAGE_DEFAULT", "SPEECH_GATE_SEND_DEFAULT",
        "SPEECH_GATE_ENGAGE_BY_GROUP", "SPEECH_GATE_SEND_BY_GROUP",
        "SPEECH_SEND_MAX_QUEUE_SECONDS", "SPEECH_SEND_MAX_ANCHOR_SECONDS")


@pytest.mark.parametrize('raw,expected', [('42.5', 42.5), ('0', 30), ('nan', 30)])
def test_runtime_freshness_settings(monkeypatch, raw, expected):
    bridge = load(monkeypatch, SPEECH_SEND_MAX_QUEUE_SECONDS=raw, SPEECH_SEND_MAX_ANCHOR_SECONDS=raw)
    assert bridge.SPEECH_SEND_MAX_QUEUE_SECONDS == expected
    assert bridge.SPEECH_SEND_MAX_ANCHOR_SECONDS == expected


def load(monkeypatch, **values):
    # Test explicit env/defaults without reading deployment settings.
    monkeypatch.setattr(config_utils, "load_dotenv", lambda path: None)
    for key in KEYS:
        monkeypatch.delenv(key, raising=False)
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return load_bridge_module()


@pytest.mark.parametrize("raw,expected", [(None, .2), ("", .2), ("0.7", .7), ("0", 0.0),
    ("1", 1.0), ("nan", .2), ("inf", .2), ("-0.1", .2), ("1.1", .2), ("invalid", .2)])
def test_env_probability_is_finite_and_bounded(raw, expected):
    assert speech_gate.configured_probability(raw, default=.2) == expected


def test_runtime_has_frozen_defaults_and_empty_overrides(monkeypatch):
    bridge = load(monkeypatch)
    assert bridge.SPEECH_GATE_ENABLED is False
    assert bridge.SPEECH_GATE_ENGAGE_DEFAULT == .2
    assert bridge.SPEECH_GATE_SEND_DEFAULT == .5
    assert bridge.SPEECH_GATE_ENGAGE_BY_GROUP == bridge.SPEECH_GATE_SEND_BY_GROUP == {}


def test_runtime_uses_existing_group_map_parser(monkeypatch):
    bridge = load(monkeypatch, SPEECH_GATE_ENABLED="true", SPEECH_GATE_ENGAGE_DEFAULT="0.4",
        SPEECH_GATE_SEND_DEFAULT="0.6", SPEECH_GATE_ENGAGE_BY_GROUP="101=1，202:0",
        SPEECH_GATE_SEND_BY_GROUP="101=0,202:1")
    assert bridge.SPEECH_GATE_ENABLED is True
    assert bridge.SPEECH_GATE_ENGAGE_DEFAULT == .4 and bridge.SPEECH_GATE_SEND_DEFAULT == .6
    assert bridge.SPEECH_GATE_ENGAGE_BY_GROUP == {101: 1.0, 202: 0.0}
    assert bridge.SPEECH_GATE_SEND_BY_GROUP == {101: 0.0, 202: 1.0}
    event = {"message_id": 12, "time": 1800000000}
    assert speech_gate.opportunity_gate(101, event, engage_by_group=bridge.SPEECH_GATE_ENGAGE_BY_GROUP,
        default_p=bridge.SPEECH_GATE_ENGAGE_DEFAULT).enter
    assert not speech_gate.send_gate(101, event, send_by_group=bridge.SPEECH_GATE_SEND_BY_GROUP,
        default_p=bridge.SPEECH_GATE_SEND_DEFAULT, obligation=False).enter


def test_invalid_env_and_overrides_cannot_expand_to_full_admission(monkeypatch):
    bridge = load(monkeypatch, SPEECH_GATE_ENGAGE_DEFAULT="nan", SPEECH_GATE_SEND_DEFAULT="nonsense",
        SPEECH_GATE_ENGAGE_BY_GROUP="101=inf", SPEECH_GATE_SEND_BY_GROUP="101=2")
    event = {"message_id": 12, "time": 1800000000}
    assert bridge.SPEECH_GATE_ENGAGE_DEFAULT == .2 and bridge.SPEECH_GATE_SEND_DEFAULT == .5
    assert speech_gate.opportunity_gate(101, event, engage_by_group=bridge.SPEECH_GATE_ENGAGE_BY_GROUP,
        default_p=bridge.SPEECH_GATE_ENGAGE_DEFAULT).p == .2
    assert speech_gate.send_gate(101, event, send_by_group=bridge.SPEECH_GATE_SEND_BY_GROUP,
        default_p=bridge.SPEECH_GATE_SEND_DEFAULT, obligation=False).p == .5
