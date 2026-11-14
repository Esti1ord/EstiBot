"""Only the original daily-luck command bypasses model selection."""
import asyncio

import pytest

from test_conversation_controller_runtime import configure
from test_direct_reply_inflight import make_at_event


def prepare(monkeypatch, tmp_path, text="jrrp"):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "JRRP_STATE_FILE", tmp_path / "luck.json")
    monkeypatch.setattr(bridge, "JRRP_RESULTS_FILE", tmp_path / "results.json")
    event = make_at_event(text=text, message_id=771)
    event["message"] = [{"type": "text", "data": {"text": text}}]
    sent = []
    async def send(group, reply, event, trigger, log_type, **kwargs):
        sent.append((group, reply, event["user_id"], trigger, kwargs))
        return {"ok": True, "replied": True, "trigger": trigger}
    def forbidden(*args, **kwargs):
        pytest.fail("daily-luck command reached model admission or another command router")
    monkeypatch.setattr(bridge, "send_immediate_reply", send)
    monkeypatch.setattr(bridge, "select_command_action", forbidden)
    monkeypatch.setattr(bridge, "should_trigger_direct_reply", forbidden)
    monkeypatch.setattr(bridge.native_chat, "complete", forbidden)
    return bridge, event, sent


@pytest.mark.parametrize("text", ["jrrp", "JRRP", " jrrp ", "jrro", "JRRO"])
def test_bare_command_sends_without_at_or_model_and_reuses_daily_state(monkeypatch, tmp_path, text):
    bridge, event, sent = prepare(monkeypatch, tmp_path, text)
    async def run():
        assert (await bridge.process_onebot_event(event))["replied"]
        repeated = {**event, "message_id": 772}
        assert (await bridge.process_onebot_event(repeated))["replied"]
    asyncio.run(run())
    assert len(sent) == 2
    assert all(s[0] == event["group_id"] and s[2] == event["user_id"] and s[3] == "jrrp" for s in sent)
    assert sent[0][4]["first_draw"] is True
    assert sent[1][4]["first_draw"] is False
    assert sent[1][1] == bridge.jrrp.ALREADY_DRAWN_REPLY


@pytest.mark.parametrize("denial", ["private", "other_group", "blocked_user", "duplicate_event"])
def test_command_keeps_existing_access_and_duplicate_checks(monkeypatch, tmp_path, denial):
    bridge, event, sent = prepare(monkeypatch, tmp_path)
    if denial == "private":
        event["message_type"] = "private"
    elif denial == "other_group":
        monkeypatch.setattr(bridge, "is_allowed_group", lambda event: False)
    elif denial == "blocked_user":
        monkeypatch.setattr(bridge, "group_access_enabled", lambda group: True)
        monkeypatch.setattr(bridge, "sender_access_permitted", lambda event: False)
    else:
        monkeypatch.setattr(bridge, "mark_event_seen", lambda event: False)
    result = asyncio.run(bridge.process_onebot_event(event))
    assert result["ignored"] == ("not_group_message" if denial == "private" else denial)
    assert not sent and not bridge.JRRP_STATE_FILE.exists()
