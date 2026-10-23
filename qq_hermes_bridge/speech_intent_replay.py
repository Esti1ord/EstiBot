"""Offline source rendering and proposal replay, without model or delivery I/O.

Inputs are local fixture cases and caller-supplied submission steps. Read tools
return fixture data only: no archives, image downloads, network or OneBot calls.
The approved corpus includes de-identified real cases; this module has no live
provider mode. Structural acceptance is never semantic scoring.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import reply_actions, speaker_identity, speech_intent, transcript_prompt, turn_understanding

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/group_speech_intent.json"
ACCOUNTS = {"甲": "111", "乙": "222", "丙": "333", "丁": "444", "小岚": "999"}


def _author(text: str) -> str:
    return next((name for name in ACCOUNTS if text.startswith(name)), "")


def build_case(case: dict) -> tuple[list[dict], reply_actions.Targets]:
    """Preserve the case's current author; expected labels never enter inputs."""
    accounts = speaker_identity.GroupAccounts(101, ACCOUNTS["小岚"])
    for name, uid in ACCOUNTS.items():
        accounts.observe(uid, name)
    recent = []
    for i, text in enumerate(case["history"], 1):
        name = _author(text)
        if not name:
            raise ValueError("fixture_author")
        recent.append({"group_id": 101, "message_id": str(100 + i), "user_id": ACCOUNTS[name],
                       "name": name, "text": text, "timestamp": 1792728000 + i})
    name = _author(case["current"])
    if not name:
        raise ValueError("fixture_author")
    text = case["current"].removeprefix(name + "：")
    segments = [{"type": "text", "data": {"text": text}}]
    if case["actual_at"]:
        segments.insert(0, {"type": "at", "data": {"qq": ACCOUNTS["小岚"]}})
    event = {"message_type": "group", "group_id": 101, "self_id": 999,
             "user_id": int(ACCOUNTS[name]), "message_id": 200,
             "sender": {"nickname": name}, "message": segments}
    targets = reply_actions.build(event, recent, accounts, current_text=text)
    history = [{"message": row["message_id"], "author": accounts.label(row["user_id"]),
                "name": row["name"], "text": row["text"]} for row in recent]
    images = [{"image": int(number), "status": "尚未读取"} for number in case.get("images", {})]
    current = {"message": "200", "author": accounts.label(ACCOUNTS[name]), "name": name,
               "actual_mentions": [accounts.label("999")] if case["actual_at"] else [], "text": text}
    messages = [{"role": "system", "content": transcript_prompt.SYSTEM + "\n" + speech_intent.POLICY},
                {"role": "user", "content": "近期原始群聊：\n" + json.dumps(history, ensure_ascii=False)},
                {"role": "user", "content": "本轮图片目录：" + json.dumps(images, ensure_ascii=False)},
                {"role": "user", "content": "刚收到的消息：\n" + json.dumps(current, ensure_ascii=False)},
                {"role": "user", "content": "本轮来源目录：\n" + targets.control_catalog()}]
    return messages, targets


class FixtureTools:
    def __init__(self, case: dict):
        self.case = case

    def execute(self, name: str, arguments: dict) -> str:
        if name not in turn_understanding.READ_TOOLS or type(arguments) is not dict:
            raise ValueError("fixture_tool")
        if name == "open_images":
            numbers = arguments.get("images")
            if (type(numbers) is not list or not 1 <= len(numbers) <= 8
                    or any(type(number) is not int or str(number) not in self.case.get("images", {}) for number in numbers)):
                raise ValueError("fixture_images")
            return "\n".join("图片" + str(number) + "：" + self.case["images"][str(number)] for number in numbers)
        return "夹具没有额外资料；全部原话已在当前输入，本次查询未取得新结果。"


def replay(case: dict, steps: list[dict]) -> dict:
    """Replay submitted steps only; do not invent proposals from human gold."""
    _, targets = build_case(case)
    state = speech_intent.SpeechIntent(targets, image_count=lambda: len(case.get("images", {})))
    fixture_tools = FixtureTools(case)
    if type(steps) is not list or len(steps) > 64:
        raise ValueError("fixture_steps")
    events, accepted = [], False
    for step in steps:
        if type(step) is not dict or set(step) != {"tool", "arguments"} or type(step["tool"]) is not str:
            raise ValueError("fixture_step")
        name, arguments = step["tool"], step["arguments"]
        if name == speech_intent.NAME:
            accepted = state.submit(arguments)
            events.append({"stage": "intent", "ok": accepted, "error_code": state.error_code})
        else:
            try:
                fixture_tools.execute(name, arguments)
            except ValueError:
                events.append({"stage": "fixture_tool", "ok": False})
                continue
            observation = "o" + str(len(state.observations) + 1)
            state.observations.add(observation)
            events.append({"stage": "fixture_tool", "tool": name, "ok": True, "observation": observation})
    return {"id": case["id"], "accepted": accepted, "has_point": state.has_point(),
            "proposal": state.proposal, "events": events}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    parser.add_argument("--submissions", type=Path, required=True,
                        help="local JSON list of {id, steps}; no model requests")
    args = parser.parse_args(argv)
    try:
        cases = json.loads(args.fixture.read_text(encoding="utf-8"))["cases"]
        by_id = {case["id"]: case for case in cases}
        submissions = json.loads(args.submissions.read_text(encoding="utf-8"))
        if type(submissions) is not list or len(submissions) > len(cases):
            raise ValueError("fixture_submissions")
        seen, results = set(), []
        for row in submissions:
            if type(row) is not dict or set(row) != {"id", "steps"} or row["id"] in seen:
                raise ValueError("fixture_submission")
            seen.add(row["id"])
            results.append(replay(by_id[row["id"]], row["steps"]))
    except (OSError, ValueError, KeyError, TypeError):
        print(json.dumps({"error": "invalid_replay_input"}))
        return 2
    accepted = sum(result["accepted"] for result in results)
    print(json.dumps({"cases": len(results), "accepted": accepted, "rejected": len(results) - accepted,
                      "semantic_review": "not_evaluated"}))
    return 0 if accepted == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
