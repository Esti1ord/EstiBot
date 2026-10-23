import asyncio

import pytest

from qq_hermes_bridge import command_utils
from test_persona_and_commands import load_bridge_module, make_event


@pytest.mark.parametrize("text", ["/context。", "/CONTEXT!?", "请看 /context！", "/context 参数", "/context"])
def test_context_accepts_command_terminators(text):
    assert command_utils.is_context_command(text)


@pytest.mark.parametrize("text", ["/contextual", "/context呢", "/context。呢", "/context.md", "https://example.com/context。", "今天/context。"])
def test_context_does_not_match_words_paths_or_natural_language_suffixes(text):
    assert not command_utils.is_context_command(text)


def test_punctuated_command_routes_to_own_group_without_model_or_context_echo(monkeypatch):
    bridge = load_bridge_module()
    bridge.BRIDGE_INBOUND_TOKEN = ""
    bridge.MIN_SECONDS_BETWEEN_REPLIES = 0
    bridge.MAX_REPLY_CHARS = 360
    bridge._recent_messages_by_group.clear()
    bridge._context_summaries_by_group.clear()
    bridge.recent_messages_for_group(101).append({"role": "用户", "name": "甲", "text": "当前群的虚构计划"})
    bridge.recent_messages_for_group(202).append({"role": "用户", "name": "乙", "text": "另一个群的虚构秘密"})
    sent = []

    def no_model(*args, **kwargs):
        pytest.fail("deterministic context command must not call a model")

    for name in ("generate_text", "generate_text_raw", "generate_direct_text_raw"):
        monkeypatch.setattr(bridge, name, no_model)

    async def send(group_id, text):
        sent.append((group_id, text))
        return {"ok": True}

    monkeypatch.setattr(bridge, "send_group_msg", send)

    class Request:
        async def json(self):
            return {**make_event(text="/context。", group_id=101), "message_id": "invented-punctuation-command"}

    result = asyncio.run(bridge.onebot_event(Request()))
    assert result["replied"] is True
    assert result["trigger"] == "context_command"
    assert len(sent) == 1 and sent[0][0] == 101
    assert "当前群的虚构计划" in sent[0][1]
    assert "另一个群的虚构秘密" not in sent[0][1]
    assert "/context" not in sent[0][1]
