import asyncio
import hashlib
import json

import pytest

from qq_hermes_bridge import native_chat, turn_understanding, turn_understanding_replay as replay


def cases():
    raw = replay.FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == replay.FIXTURE_SHA256
    return json.loads(raw)["cases"]


@pytest.mark.parametrize("case", cases(), ids=lambda c: c["id"])
def test_fixture_render_preserves_sources_and_excludes_answers(case):
    messages, targets, accounts = replay.build_case(case)
    assert messages == replay.build_case(case)[0]
    assert targets.group_id == 101 and targets.initiator_id == "222"
    assert targets.reply_required is case["actual_at"]
    assert '"expected"' not in json.dumps(messages)
    assert all(item["role"] in {"system", "user"} for item in messages)
    assert len({row[3] for row in targets.people}) == len(targets.people)
    for mid in targets.quoted_message_ids:
        assert mid in {row[1] for row in targets.messages}
    assert accounts.label("999") in targets.control_catalog()


@pytest.mark.parametrize("enabled", [False, True])
def test_replay_uses_real_answer_loop_without_platform_or_provider_io(enabled):
    case = cases()[0]
    calls = []
    unknown = {"kind": "unknown", "ref": "", "label": "未确定"}
    proposal = {"anchor": "current", "speech_act": "评价", "addressed_to": unknown,
                "propositions": [], "evidence": [{"kind": "message", "ref": "current"}],
                "unresolved": ["指代待确认"]}
    async def complete(messages, tools, allow, *args):
        calls.append(messages)
        name = turn_understanding.NAME if enabled and len(calls) == 1 else "skip_reply"
        return native_chat.Turn(True, {"role": "assistant", "content": "", "tool_calls": [
            {"id": str(len(calls)), "type": "function", "function": {
                "name": name, "arguments": json.dumps(proposal if name == turn_understanding.NAME else {})}}]}, output_tokens=100)
    result = asyncio.run(replay.replay(case, enabled, complete))
    assert result["action"] == "silence" and result["action_matches"]
    assert len(calls) == (2 if enabled else 1)
    assert bool(result["proposal"]) is enabled
    assert all("reasoning_content" not in event for event in result["events"])


def test_replay_outputs_are_created_privately_without_overwrite(tmp_path):
    path = tmp_path / "output.json"
    replay.private_json(path, {"invented": True})
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        replay.private_json(path, {"overwrite": True})
