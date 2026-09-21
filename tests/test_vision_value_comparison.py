from scripts import compare_vision_value as study


def test_fixture_count_dimensions_and_scoring():
    cases = study.fixtures()
    assert len(cases) == 4
    import json
    for case in cases:
        assert case.png.startswith(b"\x89PNG")
        assert len(case.expected) == 4
        assert study.score(json.dumps(case.expected), case.expected) == (4, True)
        assert study.score("{}", case.expected) == (0, True)
        assert study.score("not json", case.expected) == (0, False)
    assert len(study.MODELS) * len(cases) * study.REPEATS == 32


def test_missing_unknown_and_wrong_types_do_not_score():
    assert study.score('{}', {"author": None}) == (0, True)
    assert study.score('{"count":true}', {"count": 1}) == (0, True)
    assert study.score('```json\n{"count":3}\n```', {"count": 3}) == (1, True)


def test_request_budget_and_content_safe_observation(monkeypatch):
    import asyncio
    import httpx
    import json
    case = study.fixtures()[0]
    async def post(url, **kwargs):
        assert kwargs["timeout"] == 30
        body = kwargs["body"]
        assert body["max_tokens"] == 512
        assert body["thinking"] == {"type": "disabled"}
        assert len(body["messages"][0]["content"]) == 2
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(case.expected)}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 123, "completion_tokens": 45}})
    monkeypatch.setattr(study.openai_compat, "post_json_with_total_deadline", post)
    result = asyncio.run(study.measure("deepseek-flash", case, ("https://invented.test", "private-key"), 0))
    assert result["correct"] == 4 and result["status"] == "ok"
    assert result["prompt_tokens"] == 123
    assert "private-key" not in str(result) and "QV-927" not in str(result)
