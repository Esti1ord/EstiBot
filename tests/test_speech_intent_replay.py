"""Offline mechanical replay; no semantic scoring or provider calls."""
from copy import deepcopy
import json
from pathlib import Path
import socket

import pytest

from qq_hermes_bridge import speech_intent as si, speech_intent_replay as replay
from test_speech_intent import proposal


CASES = json.loads((Path(__file__).parent / "fixtures/group_speech_intent.json").read_text())["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_render_uses_actual_speaker_and_never_gold(case):
    messages, targets = replay.build_case(case)
    author = case["current"].split("：", 1)[0]
    assert targets.initiator_id == replay.ACCOUNTS[author]
    assert targets.reply_required is case["actual_at"]
    assert '"expected"' not in json.dumps(messages)
    changed = deepcopy(case)
    changed["expected"] = {"secret": "gold-must-not-appear"}
    assert replay.build_case(changed) == (messages, targets)
    assert "gold-must-not-appear" not in json.dumps(messages)
    assert all(row["role"] in {"system", "user"} for row in messages)


def invented_case():
    return {"id": "invented", "history": ["甲发图1"], "images": {"1": "虚构算式：三加四等于七"},
            "current": "丙：@小岚 图里是什么？", "actual_at": True, "expected": {"action": "speak"}}


def test_fixture_tools_register_sources_without_network_or_runtime(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("offline replay must not open a socket")
    monkeypatch.setattr(socket, "socket", forbidden)
    case = invented_case()
    result = replay.replay(case, [
        {"tool": "open_images", "arguments": {"images": [1]}},
        {"tool": si.NAME, "arguments": proposal(evidence=[{"kind": "image", "ref": "1"},
                                                            {"kind": "observation", "ref": "o1"}])},
    ])
    assert result["accepted"] and result["has_point"]
    assert result["proposal"]["evidence"][1]["ref"] == "o1"
    assert result["events"] == [{"stage": "fixture_tool", "tool": "open_images", "ok": True,
                                  "observation": "o1"}, {"stage": "intent", "ok": True, "error_code": ""}]
    assert not {"answer", "action", "action_matches", "point_correct"} & result.keys()


def test_invalid_revision_preserves_prior_valid_proposal_and_does_not_claim_semantics():
    result = replay.replay(invented_case(), [
        {"tool": si.NAME, "arguments": proposal()},
        {"tool": si.NAME, "arguments": proposal(evidence=[{"kind": "observation", "ref": "o99"}])},
    ])
    assert not result["accepted"] and result["proposal"]["point"] == proposal()["point"]
    assert result["events"][-1]["error_code"] == "source"


@pytest.mark.parametrize("step", [
    {"tool": "web_search", "arguments": {"query": "never sent"}},
    {"tool": "read_url", "arguments": {"url": "https://invalid.example"}},
    {"tool": "send_group_msg", "arguments": {}},
    {"tool": "open_images", "arguments": {"images": [99]}},
    {"tool": "open_images", "arguments": {"images": [True]}},
])
def test_forbidden_or_unknown_reads_produce_no_observation(step):
    result = replay.replay(invented_case(), [step,
        {"tool": si.NAME, "arguments": proposal(evidence=[{"kind": "observation", "ref": "o1"}])}])
    assert not result["accepted"] and not result["events"][0]["ok"]
    assert "observation" not in result["events"][0]


def test_image_reads_return_fixture_only_and_unknown_memory_has_no_fabricated_result():
    tools = replay.FixtureTools(invented_case())
    assert "三加四" in tools.execute("open_images", {"images": [1]})
    assert "未取得" in tools.execute("query_history", {"query": "something"})


def test_cli_prints_only_counts_and_protects_content(tmp_path, capsys):
    fixture, submissions = tmp_path / "fixture.json", tmp_path / "submissions.json"
    fixture.write_text(json.dumps({"cases": [invented_case()]}))
    submissions.write_text(json.dumps([{"id": "invented", "steps": [
        {"tool": si.NAME, "arguments": proposal()}]}]))
    assert replay.main(["--fixture", str(fixture), "--submissions", str(submissions)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result == {"cases": 1, "accepted": 1, "rejected": 0, "semantic_review": "not_evaluated"}
