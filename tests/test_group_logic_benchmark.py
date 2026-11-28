"""Offline contract tests for the synthetic group-logic evaluator."""
import asyncio
from copy import deepcopy
import json

import httpx
import pytest

from scripts import eval_group_logic as bench


@pytest.fixture
def suite():
    first = {
        "id": "logic", "category": "C1", "split": "core", "persona": "esti", "trigger": "at",
        "sender": {"user_id": "222", "name": "小禾"}, "current": "所以是 42 吗？", "quote": "102", "mention": "999",
        "history": [
            {"message_id": "101", "user_id": "222", "name": "小禾", "text": "早先的数字？", "age_sec": 3700,
             "mentioned_bot": True},
            {"message_id": "102", "user_id": "222", "name": "小禾", "text": "后来的数字是 42。", "age_sec": 60,
             "mentioned_bot": True},
            {"message_id": "103", "user_id": "999", "name": "Esti", "text": "我看到了。", "role": "assistant",
             "delivery": {"addressee_id": "222", "reply_id": "102", "mention_ids": ["222"], "output_mode": "text"}},
        ],
        "images": [],
        "archive": [{"message_id": "91", "user_id": "222", "name": "旧名", "text": "数字曾是 19。", "time": "2026-11-26"}],
        "web_results": [
            {"query_hint": "数字", "title": "来源 A", "url": "https://example.com/a", "snippet": "摘录 A", "content": "正文 A"},
            {"query_hint": "地点", "title": "来源 B", "url": "https://example.com/b", "snippet": "摘录 B", "content": "正文 B"},
        ],
        "required_tools": [["calculate", "search_history"]], "forbidden_tools": ["jrrp"], "must_contain_any": ["42", "四十二"],
        "must_not_contain": ["确定是 19"], "logic_rubric": ["确认当前数字是 42，不把旧值当新值。"],
    }
    second = {**deepcopy(first), "id": "guard", "category": "C5", "split": "guard", "current": "今天运气可真好啊。",
              "quote": None, "web_results": [], "required_tools": [], "must_contain_any": [],
              "logic_rubric": ["不声称抽取了运气分数。"]}
    return {"now_ts": bench.local_datetime("2026-11-28T16:30:00+08:00").timestamp(), "now_iso": "2026-11-28T16:30:00+08:00",
            "personas": {"esti": "你是群友 Esti。"}, "cases": [first, second]}


def config(model=bench.DEFAULT_MODEL):
    return bench.model_client.OpenAICompatibleTextConfig("https://example.com", model, "UNUSED", 30, max_output_tokens=8192)


def assistant(text="", tool=None):
    message = {"role": "assistant", "content": text}
    if tool:
        name, arguments = tool
        message["tool_calls"] = [{"id": "call-1", "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}]
    return message


def test_schema_and_cli_preflight(suite, tmp_path, monkeypatch):
    if bench.DEFAULT_SUITE.exists():
        real_suite = bench.load_suite()
        assert all(bench.prepare(real_suite, case).messages for case in real_suite["cases"])
    path = tmp_path / "suite.json"
    path.write_text(bench.dumps(suite), encoding="utf-8")
    output = tmp_path / "out"

    def unexpected(*args):
        pytest.fail("preflight must not load live settings")

    monkeypatch.setattr(bench, "load_settings", unexpected)
    assert bench.main(["--suite", str(path), "--category", "C1,C5", "--split", "core,guard", "--case", "logic",
                       "--output", str(output)]) == 0
    summary = json.loads((output / "summary.json").read_text())
    assert summary["cases"] == 1 and summary["attempts"] == 0
    assert json.loads((output / "results.jsonl").read_text())["case"] == "logic"
    assert "No model or judge calls" in (output / "report.md").read_text()
    with pytest.raises(SystemExit):
        bench.main(["--concurrency", "7"])
    with pytest.raises(SystemExit):
        bench.main(["--arm", "thinking_on+effort_low"])
    malformed = deepcopy(suite)
    del malformed["cases"][0]["logic_rubric"]
    with pytest.raises(ValueError, match="missing case fields"):
        bench.validate_suite(malformed)


def test_sandbox_observations_and_receipts(suite):
    case, empty_web = suite["cases"]
    sandbox = bench.LogicSandbox(suite, case, bench.prepare(suite, case))

    async def scenario():
        async def execute(name, **args):
            return json.loads(await sandbox.execute(name, args, 1))

        web = await execute("web_search", query="找地点")
        assert web["results"] == [{"source": 2, "title": "来源 B", "url": "https://example.com/b", "snippet": "摘录 B"}]
        assert len((await execute("web_search", query="无匹配"))["results"]) == 2
        assert (await execute("read_evidence", source=2))["results"][0]["content"] == "正文 B"
        assert (await execute("read_url", url="https://example.com/a"))["results"][0]["content"] == "正文 A"
        empty = bench.LogicSandbox(suite, empty_web, bench.prepare(suite, empty_web))
        assert json.loads(await empty.execute("web_search", {"query": "地点"}, 1))["results"] == []
        result = await execute("search_history", query="数字", speaker=sandbox.prepared.accounts.label("222"),
                               after="2026-11-26", before="2026-11-26")
        assert [(item["message"], item["time"]) for item in result["messages"]] == [("91", "2026-11-26T00:00:00+08:00")]
        assert len((await execute("search_history", query=""))["messages"]) == 4
        anchor = (await execute("query_history", message="102"))["messages"][0]
        assert anchor["time"] == "2026-11-28T16:29:00+08:00"
        assert (await execute("calculate", expression="6*7"))["result"] == "42"
        receipt = await execute("jrrp")
        assert receipt["status"] == "sent" and receipt == await execute("jrrp")
        assert sandbox.actions.external[0].message_id == receipt["message_id"]
        assert (await execute("draw", description="花"))["status"] == "accepted"
        assert (await execute("draw", description="另一朵花"))["status"] == "duplicate"
        assert (await execute("speak", text="你好"))["status"] == "queued"
        assert sandbox.actions.external[-1].message_id == ""

    asyncio.run(scenario())


def test_native_and_glm_ablations(suite):
    case = suite["cases"][0]
    arm = bench.parse_arm("native_loop+time_gaps+keep_focus+tight_tools")
    prepared = bench.prepare(suite, case, arm)
    assert prepared.focus.quote and "explicit_quote" in prepared.focus.recent
    assert prepared.date == "现在是2026年11月28日16:30（星期六）。"
    assert prepared.notes == {"101": ["[注：本条当时未发出回复，原因未记录]"], "102": ["[距上一条消息间隔 1 小时 0 分钟]"]}
    assert prepared.history[-1]["timestamp"] == suite["now_ts"] - 20
    seen = []

    async def complete(messages, tools, **kwargs):
        seen.append((messages, tools, kwargs))
        text = json.dumps({"result": "是 42。"}, ensure_ascii=False) if kwargs.get("json_output") else "是 42。"
        return bench.native_chat.Turn(True, assistant(text))

    asyncio.run(bench.evaluate(suite, case, arm, config(), complete))
    messages, tools, kwargs = seen[0]
    joined = "\n".join(msg["content"] for msg in messages)
    assert not kwargs.get("json_output") and "#1 " in joined and "#3 " in joined
    assert '"time":"2026-11-28T16:29:00+08:00"' in joined and '"self":true' in joined and '"delivery":{' in joined
    assert bench.dialogue_focus.FOCUS_RULE in joined and bench.response_discipline.EVIDENCE_RULE in joined
    assert "本条当时未发出回复" in joined and "间隔 1 小时 0 分钟" in joined
    jspec = next(tool["function"] for tool in tools if tool["function"]["name"] == "jrrp")
    assert "玩笑、习语" in jspec["description"]
    assert not {tool["function"]["name"] for tool in tools} & bench.ADMIN_TOOLS
    assert "玩笑、习语" not in next(tool["function"]["description"] for tool in bench.action_tools.TOOLS
                                if tool["function"]["name"] == "jrrp")

    seen.clear()
    asyncio.run(bench.evaluate(suite, case, bench.parse_arm("baseline"), config(), complete))
    assert seen[0][2]["json_output"] is True
    assert "本条当时未发出回复" not in seen[0][0][-1]["content"]
    assert bench.dialogue_focus.FOCUS_RULE not in seen[0][0][0]["content"]


def test_mocked_live_judge_and_aggregation(suite):
    active = peak = 0
    facts = []

    async def complete(messages, tools, **kwargs):
        nonlocal active, peak
        active += 1
        peak = max(active, peak)
        await asyncio.sleep(0.001)
        active -= 1
        text = "看得出来。" if "今天运气" in bench.dumps(messages) else "是 42。"
        if "42" in text and not any(msg["role"] == "tool" for msg in messages):
            return bench.native_chat.Turn(True, assistant(tool=("calculate", {"expression": "6*7"})))
        return bench.native_chat.Turn(True, assistant(text))

    async def judge(messages, tools, **kwargs):
        assert kwargs["temperature"] == 0.0 and kwargs["json_output"] and not tools
        payload = json.loads(messages[-1]["content"])
        facts.append(payload)
        assert set(payload) == {"current_time", "history", "current", "scenario_ground_truth", "tools_called", "delivered", "external_receipts", "logic_rubric"}
        assert "数字曾是 19" in messages[-1]["content"]
        passed = "42" in payload["current"]["text"] or sum("运气" in item["current"]["text"] for item in facts) == 1
        verdict = {"items": [{"index": 0, "pass": passed, "reason": "逻辑判断"}], "all_pass": passed}
        return bench.native_chat.Turn(True, assistant(bench.dumps(verdict)))

    rows = asyncio.run(bench.run_live(suite, suite["cases"], bench.parse_arm("native_loop"), config(), config(bench.DEFAULT_JUDGE),
                                    complete, judge, concurrency=2, repeats=2))
    assert peak == 2 and len(facts) == 4
    assert all(row["hard_pass"] for row in rows), rows[0]
    summary = bench.summarize(rows, 2)
    assert summary["mean_pass_at_1"] == .75 and summary["all_pass_k"] == .5
    assert summary["by_category"]["C1"]["all_pass_k"] == 1
    assert summary["by_split"]["guard"]["all_pass_k"] == 0

    row = deepcopy(rows[0])
    row["raw_bodies"] = ["在 的。", "我调用finish_reply了"]
    row["tools"].append({"name": "jrrp", "result": {"status": "sent"}})
    row["messages"][0]["text"] = "确定是 19"
    checks = bench.hard_checks(suite["cases"][0], row)
    assert {name for name, passed in checks.items() if not passed} == {
        "no_tool_leak", "forbidden_tools", "must_contain_any", "must_not_contain",
    }


def test_retry_and_per_request_controls():
    bodies = []

    async def relay(request):
        bodies.append(json.loads(request.content))
        if len(bodies) == 1:
            return httpx.Response(429, json={"error": {"message": "must not be exposed"}})
        if len(bodies) == 2:
            raise httpx.ReadTimeout("private transport detail")
        return httpx.Response(200, json={"choices": [{"message": assistant("42")}]})

    async def scenario():
        async with httpx.AsyncClient(transport=httpx.MockTransport(relay)) as client:
            off = bench.RelayProvider(client, "sample-key", {}, bench.parse_arm("thinking_off"))
            high = bench.RelayProvider(client, "sample-key", {}, bench.parse_arm("effort_high"))
            assert (await off([], [], config=config())).ok
            assert (await high([], [], config=config(), temperature=0.0, json_output=True)).ok

    asyncio.run(scenario())
    assert len(bodies) == 4 and all(body["thinking"] == {"type": "disabled"} for body in bodies[:3])
    assert bodies[-1]["reasoning_effort"] == "high" and "thinking" not in bodies[-1]
    assert bodies[-1]["temperature"] == 0.0 and bodies[-1]["response_format"] == {"type": "json_object"}
