import asyncio

import pytest

from qq_hermes_bridge import matching


ALIASES = ["Esti", "Estilord", "Esti1ord", "小E"]


@pytest.mark.parametrize("text", [
    "estimated", "estimated cost: 0.01", "ESTIMATED tokens", "estimate",
    "estimation", "destination", "testing", "bestie", "presti", "esti123",
    "esti_name", "my_esti", "xestilord", "estilord2", "Esti1ord_extra", "小Estimated",
])
def test_embedded_aliases_never_trigger(text):
    assert matching.first_name_trigger(text, ALIASES) == ""


@pytest.mark.parametrize("text,expected", [
    ("esti", "Esti"), ("ESTI，在吗？", "Esti"), ("esti在吗", "Esti"),
    ("请esti看看", "Esti"), ("@esti 帮忙", "Esti"), ("（Esti）", "Esti"),
    ("estilord", "Estilord"), ("ESTILORD出来一下", "Estilord"),
    ("Esti1ord看看", "Esti1ord"), ("小e在吗", "小E"),
    ("estimated 为何这么高，esti？", "Esti"),
])
def test_exact_configured_aliases_still_trigger(text, expected):
    assert matching.first_name_trigger(text, ALIASES) == expected


def test_no_fuzzy_expansion_or_generic_phrase_behavior_change():
    assert matching.first_name_trigger("estilord", ["Esti"]) == ""
    assert matching.first_name_trigger("esti1ord", ["Esti"]) == ""
    assert matching.first_name_trigger("(E+)", ["E+"]) == "E+"
    assert matching.contains_phrase("estimated", "esti")


def test_actual_runtime_name_routing_and_at_are_independent(monkeypatch):
    import bridge
    monkeypatch.setattr(bridge, "PROACTIVE_NAME_TRIGGERS", ALIASES)
    monkeypatch.setattr(bridge, "BOT_QQ", "999")
    event = {"group_id": 101, "user_id": 22, "self_id": 999,
             "message": [{"type": "text", "data": {"text": "estimated tokens: 123"}}]}
    assert not bridge.is_name_mention(event)
    assert not bridge.should_trigger_direct_reply(event)
    event["message"].insert(0, {"type": "at", "data": {"qq": "999"}})
    assert not bridge.is_name_mention(event)
    assert bridge.should_trigger_direct_reply(event)


def test_estimated_log_does_not_enqueue_reply(monkeypatch):
    from test_direct_reply_inflight import configure_bridge, load_bridge_module
    bridge = load_bridge_module()
    configure_bridge(bridge)
    bridge.PROACTIVE_NAME_TRIGGERS = ALIASES
    monkeypatch.setattr(bridge, "generate_text_raw", lambda *a, **kw: pytest.fail("must not generate"))

    class Request:
        async def json(self):
            return {
                "post_type": "message",
                "message_type": "group",
                "group_id": 975688631,
                "user_id": 111,
                "self_id": int(bridge.BOT_QQ or 10001),
                "message_id": 2026092101,
                "sender": {"nickname": "甲"},
                "message": [{"type": "text", "data": {"text": "estimated tokens: 123; estimated cost: 0.01"}}],
            }

    result = asyncio.run(bridge.onebot_event(Request()))
    assert result["ignored"] == "not_at_me"
    assert bridge.reply_queue_size_by_kind(975688631, "direct") == 0
