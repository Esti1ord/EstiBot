import asyncio
import threading

import pytest

from qq_hermes_bridge.blocking_work import BoundedWork
from test_blocking_work import entered
from test_conversation_controller_runtime import configure
from test_conversation_controller import submit
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP


@pytest.mark.parametrize("outcome", ["complete", "timeout", "revoke", "recall"])
@pytest.mark.parametrize("real_at", [True, False])
def test_slow_context_read_does_not_stall_loop_or_use_revoked_material(monkeypatch, outcome, real_at):
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, "_prompt_build_work", BoundedWork())
    monkeypatch.setattr(bridge, "PROMPT_BUILD_TIMEOUT_SECONDS", .04 if outcome == "timeout" else 2)
    entered_db, release = threading.Event(), threading.Event()
    loop_thread = threading.get_ident()
    original = bridge.background_fact_context_for_prompt
    def slow(*args, **kwargs):
        assert threading.get_ident() != loop_thread
        entered_db.set()
        assert release.wait(3)
        return original(*args, **kwargs)
    monkeypatch.setattr(bridge, "background_fact_context_for_prompt", slow)
    seen, sent = [], []
    replies = iter([submit(), turn("虚构回答。")])
    async def complete(*args, **kwargs):
        seen.append(1)
        return next(replies)
    async def send(*args):
        sent.append(args)
        return {"status": "ok", "data": {"message_id": 61}}
    monkeypatch.setattr(bridge.native_chat, "complete", complete)
    monkeypatch.setattr(bridge, "send_group_msg", send)
    intent = {"event": make_at_event(message_id=51), "user_text": "测试问题", "trigger": "at"}
    if not real_at:
        intent["event"]["message"] = [s for s in intent["event"]["message"] if s["type"] != "at"]
    async def scenario():
        task = asyncio.create_task(bridge.process_direct_reply_intent(GROUP, intent))
        await entered(entered_db)
        assert not task.done() and not seen and not sent
        if outcome == "revoke":
            bridge._reply_trace_epochs[GROUP] = bridge._reply_trace_epochs.get(GROUP, 0) + 1
        elif outcome == "recall":
            intent["_trigger_recalled"] = True
        if outcome != "timeout":
            release.set()
        result = await asyncio.wait_for(task, 2)
        if outcome == "complete":
            assert result["replied"] and len(seen) == 2 and len(sent) == 1
        elif outcome == "timeout":
            assert not seen and len(sent) == int(real_at)
            if real_at:
                assert "读取聊天资料超时" in str(sent)
            else:
                assert result["ignored"] == "direct_participation_undecided"
        else:
            assert result["ignored"] == "direct_context_changed" and not seen and not sent
        release.set()
    try:
        asyncio.run(scenario())
    finally:
        release.set()
