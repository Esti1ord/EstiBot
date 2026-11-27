"""Reply focus changes must preserve the addressed turn and delivery contract."""
import asyncio

import pytest

from qq_hermes_bridge import generation_service, prompt_envelope, reply_actions
from test_answer_agent import turn
from test_reply_actions import configure_native


@pytest.mark.parametrize("structured", [True, False])
def test_tool_metadata_precedes_current_question_without_losing_quote_or_history(monkeypatch, structured):
    from test_direct_reply_inflight import make_at_event

    bridge = configure_native(monkeypatch)
    monkeypatch.setattr(bridge, "DIRECT_REPLY_ACTIONS_ENABLED", False)
    monkeypatch.setattr(bridge, "MODEL_FALLBACK_ENABLED", False)
    question = "这一款也看过了，换个没推荐过的。"
    quote = "先前推荐：虚构作品甲。"
    history = "另一个人以前问过价格，但本轮不问价格。"
    messages = (prompt_envelope.PromptMessage("system", "测试人设"),
                prompt_envelope.PromptMessage("user", history),
                prompt_envelope.PromptMessage("assistant", quote),
                prompt_envelope.PromptMessage("user", "【刚收到的消息】\n" + question))
    prompt = generation_service.StructuredPromptText("\n".join(m.content for m in messages), messages) if structured else question
    seen = []

    async def complete(session, *args, **kwargs):
        seen.append([dict(m) for m in session])
        return turn("换成虚构作品乙，它的反差更贴。")

    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    event = make_at_event(text=question)
    result, _ = asyncio.run(bridge.generate_direct_agent_reply(prompt, 975688631, event, {}, question))
    assert result["ok"] and len(seen) == 1
    assert sum(m["role"] == "system" for m in seen[0]) == 1
    if structured:
        assert "测试人设" in seen[0][0]["content"]
    assert seen[0][-1]["role"] == "user"
    tail = seen[0][-1]["content"]
    assert tail.partition("\n\n" + reply_actions.REQUIRED_REPLY)[0].endswith(question)
    assert tail.count(reply_actions.REQUIRED_REPLY) == 1
    assert seen[0][-2]["content"].startswith("当前时间：")
    assert not any("本轮可选图片编号" in m["content"] for m in seen[0])  # No images in this fixture.
    if structured:
        assert any(m["content"] == history for m in seen[0])
        assert any(m["role"] == "assistant" and m["content"] == quote for m in seen[0])
