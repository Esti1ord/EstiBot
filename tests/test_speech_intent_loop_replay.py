"""Local corpus rendering through the real loop with supplied synthetic turns.

No expected gold is used to generate proposals; these runs measure protocol
coverage only. They make no provider/archive/OneBot requests and score no prose.
"""
import asyncio
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import answer_agent, speech_intent as si, speech_intent_replay as replay, turn_understanding as tu
from test_answer_agent import turn
from test_speech_intent import proposal

CASES = json.loads(replay.FIXTURE.read_text())["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_corpus_runs_through_real_loop_without_gold_or_external_io(case):
    original = deepcopy(case)
    # Poison gold to prove model-facing construction and scripted turns ignore it.
    case = {**case, "expected": {"never_inject": "GOLD_MUST_NOT_ENTER_LOOP"}}
    messages, targets = replay.build_case(case)
    state = si.SpeechIntent(targets, image_count=lambda: len(case.get("images", {})))
    understanding = tu.Understanding(targets, image_count=state.image_count)
    interpretation = {"anchor": "current", "speech_act": "未评价",
        "addressed_to": {"kind": "unknown", "ref": "", "label": "未判断"},
        "propositions": [], "evidence": [{"kind": "message", "ref": "current"}],
        "unresolved": ["此回放只检查协议，不评价语义"]}
    replies = iter([turn(calls=[(tu.NAME, interpretation)]),
        turn(calls=[(si.NAME, proposal(point="虚构协议测试要点", stance="banter", target="group", evidence=[])
                    if targets.reply_required else {"anchor": "current", "has_point": False})]),
        turn("虚构协议测试正文")])
    seen = []
    async def complete(session, *args):
        assert "GOLD_MUST_NOT_ENTER_LOOP" not in json.dumps(session)
        seen.append(True)
        return next(replies)
    async def execute(*args):
        pytest.fail("this scripted protocol case needs no tool I/O")
    result = asyncio.run(answer_agent.run(messages, tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=bool, repair=str, targets=targets,
        understanding=understanding, speech_intent=state, participation_required=True))
    assert len(seen) == (3 if targets.reply_required else 2)
    assert result.delivery.action == ("speak" if targets.reply_required else "silence")
    assert not result.reason if targets.reply_required else result.reason == "silence_no_point"
    assert original["expected"] != case["expected"]
