import asyncio
from dataclasses import replace
from datetime import datetime
import json
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import httpx
import pytest

from qq_hermes_bridge import page_fetch
from qq_hermes_bridge.search import autonomous, policy
from qq_hermes_bridge.search.contracts import Evidence, EvidenceAssessment, PageVerification, SearchIntent, SearchOutcome, SearchResponse, SearchTurn
from qq_hermes_bridge.search.runtime import SearchRuntime
from test_search_runtime_v2_integration import _config


def turn(text="查一下今天的公开新闻"):
    return SearchTurn(text, "direct", datetime(2026, 9, 21, tzinfo=ZoneInfo("Asia/Shanghai")))


def result(url="https://example.com/a", text="invented excerpt", *, page=False):
    item = Evidence("invented", url, text, page_verification=PageVerification("verified", text) if page else PageVerification())
    return SearchOutcome("ok", SearchIntent("search", "unknown", ""), SearchResponse(True, (item,)), None, text)


def run(actions, outcomes=(), *, text="查一下今天的公开新闻", max_rounds=8):
    prompts, calls = [], []
    outcomes = list(outcomes)
    async def decide(prompt, timeout):
        prompts.append(prompt)
        value = actions.pop(0)
        if isinstance(value, BaseException):
            raise value
        return json.dumps(value) if isinstance(value, dict) else value
    async def search(source, argument, timeout):
        calls.append(("search", argument))
        return outcomes.pop(0)
    async def read(source, argument, timeout):
        calls.append(("read", argument))
        return outcomes.pop(0)
    out = asyncio.run(autonomous.search_autonomous(turn(text), decide=decide, search=search, read_url=read, max_rounds=max_rounds))
    return out, prompts, calls


@pytest.mark.parametrize("text", ["帮我查今天的股价", "谁推荐过那个键盘", "今天的 GDP 有多少", "好耶"])
def test_model_answer_is_final_authority_not_keyword_rules(text, monkeypatch):
    monkeypatch.setattr(policy, "classify_search_intent", lambda *a, **k: pytest.fail("rules must not run"))
    out, prompts, calls = run([{"action":"answer"}], text=text)
    assert out.status == "not_required" and not calls and len(prompts) == 1


def test_model_can_search_memory_worded_question_without_history_input():
    out, _, calls = run([{"action":"web_search","query":"公共事件"},{"action":"answer"}], [result()], text="还记得那个公开的新闻吗")
    assert out.status == "ok" and len(calls) == 1


def test_planner_prioritizes_verifying_current_model_facts_and_recheck():
    out, prompts, calls = run([{"action":"answer"}], text="6sol上线没")
    assert out.status == "not_required" and not calls
    assert "模型发布/上线、官方价格或计费" in prompts[0]
    assert "再查查" in prompts[0]


def test_no_search_context_does_not_claim_missing_online_permission():
    context = autonomous.evidence_context(None, attempted=False)
    assert "联网工具可用" in context
    assert "不要声称没有联网权限" in context
    assert "未核实信息不能编造" in context
    assert "没有联网工具" in autonomous.evidence_context(None, attempted=True)


def test_more_than_two_searches_and_sufficient_score_cannot_stop_loop():
    actions = [{"action":"web_search","query":str(i)} for i in range(4)] + [{"action":"answer"}]
    scored = replace(result(), assessment=EvidenceAssessment("sufficient", "adequate_evidence"))
    out, prompts, calls = run(actions, [scored] * 4)
    assert len(calls) == 4 and len(prompts) == 5
    assert out.assessment is None and out.followup_attempted


def test_search_then_read_and_model_selects_sources():
    actions = [{"action":"web_search","query":"invented"}, {"action":"read_url","url":"https://example.com/a"}, {"action":"answer","sources":[1]}]
    out, prompts, calls = run(actions, [result(), result(text="invented full page", page=True)])
    assert calls == [("search","invented"),("read","https://example.com/a")]
    assert len(out.response.results) == 1
    assert out.response.results[0].page_verification.excerpt == "invented full page"
    assert "invented full page" in prompts[-1]


def test_user_url_numeric_path_preserved_without_identifier_sanitizer_corruption():
    url = "https://example.com/articles/12345678"
    out, prompts, calls = run([{"action":"read_url","url":url},{"action":"answer"}], [result(url, page=True)], text="读一下 " + url)
    assert url in prompts[0] and calls == [("read",url)] and out.status == "ok"


def test_repeated_tool_returns_feedback_then_model_can_change_query():
    action = {"action":"web_search","query":"invented"}
    out, prompts, calls = run([action, action, {"action":"web_search","query":"different"},{"action":"answer"}], [result(),result("https://example.com/b")])
    assert len(calls) == 2 and "已执行过" in prompts[2]
    assert len(out.response.results) == 2


def test_invalid_action_recovery_does_not_invoke_rule_search():
    out, prompts, calls = run(["bad JSON", {"action":"answer"}])
    assert not calls and len(prompts) == 2


def test_model_error_does_not_invoke_legacy_fallback():
    out, _, calls = run([TimeoutError()])
    assert not calls and out.response is None


def test_failed_tool_does_not_discard_previous_sources():
    failed = replace(result(), status="failed", response=SearchResponse(False, error_type="timeout"))
    out, _, _ = run([{"action":"web_search","query":"a"},{"action":"web_search","query":"b"},{"action":"answer"}], [result(),failed])
    assert out.status == "ok" and len(out.response.results) == 1


def test_budget_stop_preserves_fetched_sources_for_final_answer():
    out, _, calls = run([{"action":"web_search","query":"a"}], [result()], max_rounds=1)
    assert len(calls) == 1 and out.status == "ok"


@pytest.mark.parametrize("url", ["http://127.0.0.1/admin", "http://localhost/", "http://10.0.0.1/", "file:///etc/passwd", "https://user:pass@example.com/"])
def test_unsafe_url_is_not_a_valid_tool_action(url):
    assert autonomous.parse_action(json.dumps({"action":"read_url","url":url})) is None


def test_direct_tool_calls_provider_once_without_orchestrator(monkeypatch):
    calls = []
    class Provider:
        def search(self, request):
            calls.append(request)
            return result().response
    stack = SimpleNamespace(primary=Provider())
    runtime = SearchRuntime(config=_config(), v2_stack=stack)
    monkeypatch.setattr(policy, "classify_search_intent", lambda *a, **k: pytest.fail("no classification"))
    out = asyncio.run(runtime.search_tool(turn(), "invented query", 2))
    assert len(calls) == 1 and calls[0].query == "invented query"
    assert out.status == "ok" and out.assessment is None


def test_read_url_fetches_body_and_blocks_private_dns():
    calls = []
    def transport(request):
        calls.append(request)
        return httpx.Response(200, headers={"content-type":"text/html"}, text="<p>Invented public page body with enough characters to be extracted correctly.</p>")
    def resolver(host, port, *args, **kwargs):
        return [(2, 1, 6, "", ("93.184.216.34" if host == "example.com" else "127.0.0.1", port))]
    fetcher = page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(enabled=True), transport=httpx.MockTransport(transport), resolver=resolver)
    runtime = SearchRuntime(config=_config(), v2_stack=SimpleNamespace(fetcher=fetcher))
    good = asyncio.run(runtime.read_url_tool(turn(), "https://example.com/a", 2))
    bad = asyncio.run(runtime.read_url_tool(turn(), "https://internal.example/a", 2))
    assert good.status == "ok" and good.response.results[0].page_verification.excerpt
    assert bad.status == "failed" and len(calls) == 1


def test_cancellation_propagates_without_more_tools():
    with pytest.raises(asyncio.CancelledError):
        run([asyncio.CancelledError()])


def test_model_reader_can_use_prefix_of_large_page_but_legacy_still_rejects():
    import time
    html = "<p>Invented readable public paragraph repeated for a large page.</p>" * 2000
    def handler(request):
        return httpx.Response(200, headers={"content-type":"text/html", "content-length":str(len(html))}, text=html)
    def resolver(host, port, *args, **kwargs):
        return [(2,1,6,"",("93.184.216.34",port))]
    fetcher = page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(enabled=True, max_bytes=32768), transport=httpx.MockTransport(handler), resolver=resolver)
    legacy = fetcher.fetch("https://example.com/", "public", deadline=time.monotonic()+2)
    partial = fetcher.fetch("https://example.com/", "public", deadline=time.monotonic()+2, allow_truncated=True)
    assert not legacy.ok and legacy.error_type == "too_large"
    assert partial.ok and "后续正文未读取" in partial.excerpt
    assert len(partial.excerpt) <= fetcher.config.max_excerpt_chars
