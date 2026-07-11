import pytest
import threading
from concurrent.futures import ThreadPoolExecutor

from qq_hermes_bridge import search_service


@pytest.mark.parametrize(
    ("text", "action", "reason"),
    [
        ("帮我搜一下 OpenAI 最新消息", "search", "explicit_search"),
        ("这个软件现在最新版本是什么", "search", "current"),
        ("明天上海天气怎么样", "search", "volatile"),
        ("这家公司去年营收和增长率多少", "search", "high_risk_metric"),
        ("这个官宣是真的吗", "search", "external_fact"),
        ("总结一下刚才群里的讨论", "answer", "local_or_transform"),
        ("你觉得这个梗好笑吗", "answer", "subjective"),
        ("解释概念：什么是递归", "answer", "stable_knowledge"),
        ("给我写一个 Python 排序函数", "answer", "stable_knowledge"),
    ],
)
def test_deterministic_search_policy(text, action, reason):
    decision = search_service.decide_search(text)

    assert decision.action == action
    assert decision.reason == reason


def test_search_query_sanitization_removes_private_chat_identifiers_and_bounds_length():
    query = search_service.sanitize_search_query(
        "[CQ:at,qq=3975680980] @群友A 查一下 QQ: 123456789 群号 975805598 " + "新闻" * 200,
        max_chars=80,
    )

    assert "CQ:" not in query
    assert "@群友A" not in query
    assert "3975680980" not in query
    assert "123456789" not in query
    assert "975805598" not in query
    assert len(query) <= 80
    assert "查一下" in query


def test_search_query_sanitization_preserves_public_dates():
    query = search_service.sanitize_search_query("查 foo@example.com 在 20260711 的发布会，QQ 123456789")

    assert "foo@example.com" in query
    assert "20260711" in query
    assert "123456789" not in query


def test_empty_policy_input_requests_clarification():
    assert search_service.decide_search("  ") == search_service.SearchDecision(
        action="clarify", reason="empty_input"
    )


def test_search_query_sanitization_rejects_non_text_context_objects():
    assert search_service.sanitize_search_query({"message": "private group context"}) == ""


def test_search_service_sanitizes_and_caches_success_until_ttl():
    calls = []
    clock = [100.0]

    class Provider:
        def search(self, request):
            calls.append(request)
            return search_service.SearchResponse(
                ok=True,
                results=(search_service.SearchEvidence("Title", "https://example.test/a", "Snippet"),),
            )

    service = search_service.SearchService(
        Provider(), cache_ttl_seconds=10, now_fn=lambda: clock[0]
    )
    request = search_service.SearchRequest("[CQ:at,qq=123456789] @群友 最新新闻", max_results=3)

    first = service.search(request)
    second = service.search(request)
    clock[0] = 111.0
    third = service.search(request)

    assert first.ok is True and first.cached is False
    assert second.ok is True and second.cached is True
    assert third.ok is True and third.cached is False
    assert len(calls) == 2
    assert calls[0].query == "最新新闻"


def test_search_service_does_not_cache_failures_or_empty_sanitized_queries():
    calls = []

    class Provider:
        def search(self, request):
            calls.append(request)
            return search_service.SearchResponse(ok=False, error_type="timeout")

    service = search_service.SearchService(Provider(), cache_ttl_seconds=60)

    assert service.search(search_service.SearchRequest("QQ: 123456789")).error_type == "empty_sanitized_query"
    assert service.search(search_service.SearchRequest("最新新闻")).error_type == "timeout"
    assert service.search(search_service.SearchRequest("最新新闻")).error_type == "timeout"
    assert len(calls) == 2


def test_search_service_coalesces_concurrent_identical_queries():
    calls = []
    entered = threading.Event()
    release = threading.Event()

    class Provider:
        def search(self, request):
            calls.append(request)
            entered.set()
            assert release.wait(timeout=2)
            return search_service.SearchResponse(
                ok=True,
                results=(search_service.SearchEvidence("Title", "https://example.test/a", "Snippet"),),
            )

    service = search_service.SearchService(Provider(), cache_ttl_seconds=60)
    request = search_service.SearchRequest("最新新闻", category="unbounded-user-value")
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(service.search, request)
        assert entered.wait(timeout=2)
        second = executor.submit(service.search, request)
        release.set()
        responses = (first.result(timeout=2), second.result(timeout=2))

    assert len(calls) == 1
    assert calls[0].category == "general"
    assert all(response.ok for response in responses)
    assert sorted(response.cached for response in responses) == [False, True]
