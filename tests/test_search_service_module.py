import pytest
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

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
        ("帮我搜一下刚才群里谁说了这句话", "answer", "local_or_transform"),
        ("帮我搜一下大家怎么看这部电影，你觉得呢", "search", "explicit_search"),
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


def test_search_policy_and_plan_reject_non_text_prompt_or_event_objects_without_stringifying_them():
    private_event = {"message": "帮我搜最新消息", "prompt": "private group context"}

    decision = search_service.decide_search(private_event)
    plan = search_service.build_search_plan(private_event)

    assert decision == search_service.SearchDecision(action="clarify", reason="invalid_input")
    assert plan.queries == ()
    assert "private group context" not in repr(plan)


@pytest.mark.parametrize(
    ("text", "expected_fragment"),
    [
        ("帮我搜一下 OpenAI 最新消息", "official latest news"),
        ("这个软件现在最新版本是什么", "2026-07-11"),
        ("明天上海天气怎么样", "2026-07-12"),
        ("这家公司去年营收和增长率多少", "统计口径"),
        ("这个官宣是真的吗", "官方 原始来源"),
        ("帮我查一下 Arc 是哪家公司", "全称 官方"),
    ],
)
def test_search_plan_builds_bounded_complementary_queries(text, expected_fragment):
    plan = search_service.build_search_plan(text, max_results=7, total_budget_seconds=4, today=date(2026, 7, 11))

    assert plan.decision.action == "search"
    assert 1 <= len(plan.queries) <= 4
    assert len({query.casefold() for query in plan.queries}) == len(plan.queries)
    assert any(expected_fragment in query for query in plan.queries)
    assert plan.max_results == 7
    assert plan.total_budget_seconds == 4


def test_search_plan_fast_path_has_no_queries_when_search_is_not_required():
    plan = search_service.build_search_plan("你觉得这个梗好笑吗")

    assert plan.decision.action == "answer"
    assert plan.queries == ()


def test_search_plan_does_not_force_today_onto_imprecise_relative_dates():
    plan = search_service.build_search_plan(
        "查一下上海下周天气",
        today=date(2026, 7, 11),
    )

    assert plan.decision.action == "search"
    assert all("2026-07-11" not in query for query in plan.queries)


def test_search_plan_sanitizes_every_base_and_expanded_query_without_context_leakage():
    plan = search_service.build_search_plan(
        "[CQ:at,qq=3975680980] @群友 查 OpenAI 最新消息 QQ: 123456789 群号 975805598",
        today=date(2026, 7, 11),
    )

    assert plan.queries
    rendered = "\n".join(plan.queries)
    assert "CQ:" not in rendered
    assert "@群友" not in rendered
    assert "3975680980" not in rendered
    assert "123456789" not in rendered
    assert "975805598" not in rendered
    assert "private group context" not in rendered


def test_search_plan_reserves_space_for_expansion_and_safely_bounds_invalid_policy_values():
    plan = search_service.build_search_plan(
        ("很长的产品名字" * 30) + "现在最新版本是什么",
        max_results="invalid",
        total_budget_seconds=float("nan"),
        today=date(2026, 7, 11),
    )

    assert plan.max_results == 5
    assert plan.total_budget_seconds == 8
    assert all(len(query) <= 200 for query in plan.queries)
    assert any("2026-07-11 最新" in query for query in plan.queries)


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


def test_search_plan_executes_concurrently_merges_in_plan_order_and_deduplicates_urls():
    entered = 0
    lock = threading.Lock()
    release = threading.Event()

    def search(request):
        nonlocal entered
        with lock:
            entered += 1
            if entered == 2:
                release.set()
        assert release.wait(timeout=1)
        if request.query == "query one":
            return search_service.SearchResponse(
                ok=True,
                results=(
                    search_service.SearchEvidence("First", "https://Example.test/a/?utm_source=feed#fragment", "one"),
                    search_service.SearchEvidence("Unique", "https://example.test/b", "two"),
                ),
            )
        return search_service.SearchResponse(
            ok=True,
            results=(
                search_service.SearchEvidence("Duplicate", "https://example.test/a", "duplicate"),
                search_service.SearchEvidence("Last", "https://example.test/c", "three"),
            ),
            cached=True,
        )

    decision = search_service.SearchDecision("search", "explicit_search", "query one")
    plan = search_service.SearchPlan(
        decision=decision,
        queries=("query one", "query two"),
        max_results=3,
        total_budget_seconds=1,
    )
    result = search_service.execute_search_plan(search, plan)

    assert result.response.ok is True
    assert [item.title for item in result.response.results] == ["First", "Unique", "Last"]
    assert result.planned_query_count == 2
    assert result.completed_query_count == 2
    assert result.successful_query_count == 2
    assert result.response.cached is False


def test_search_plan_enforces_one_overall_budget_normalizes_timeout_and_reaps_workers():
    release = threading.Event()

    def search(request):
        completed = release.wait(timeout=request.timeout_seconds)
        if not completed:
            return search_service.SearchResponse(ok=False, error_type="timeout")
        return search_service.SearchResponse(ok=True, results=(
            search_service.SearchEvidence("Late", "https://example.test/late", "late"),
        ))

    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "latest"),
        queries=("latest", "latest official"),
        total_budget_seconds=0.1,
    )
    started = time.monotonic()
    result = search_service.execute_search_plan(search, plan)
    elapsed = time.monotonic() - started
    release.set()

    assert 0.08 <= elapsed < 0.35
    assert result.response == search_service.SearchResponse(ok=False, error_type="timeout")
    assert result.timed_out is True
    assert result.completed_query_count <= 2
    assert not any(thread.name.startswith("web-search-plan") for thread in threading.enumerate())


def test_search_plan_gives_parallel_queries_one_shared_deadline_not_sequential_timeouts():
    seen_timeouts = []
    entered = threading.Barrier(4)

    def search(request):
        seen_timeouts.append(request.timeout_seconds)
        entered.wait(timeout=1)
        time.sleep(0.08)
        return search_service.SearchResponse(ok=False, error_type="empty_results")

    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "latest"),
        queries=("one", "two", "three", "four"),
        total_budget_seconds=0.3,
    )
    started = time.monotonic()
    result = search_service.execute_search_plan(search, plan)
    elapsed = time.monotonic() - started

    assert elapsed < 0.22
    assert len(seen_timeouts) == 4
    assert all(0 < timeout <= 0.3 for timeout in seen_timeouts)
    assert result.completed_query_count == 4
    assert result.timed_out is False


def test_search_plan_coalesced_wait_obeys_remaining_budget_without_evicting_owner():
    entered = threading.Event()
    release = threading.Event()

    class Provider:
        def __init__(self):
            self.calls = 0

        def search(self, _request):
            self.calls += 1
            entered.set()
            release.wait(timeout=1)
            return search_service.SearchResponse(ok=True, results=(
                search_service.SearchEvidence("Owner", "https://example.test/owner", "owner"),
            ))

    provider = Provider()
    service = search_service.SearchService(provider, cache_ttl_seconds=60)
    owner_request = search_service.SearchRequest("same query")
    with ThreadPoolExecutor(max_workers=1) as executor:
        owner = executor.submit(service.search, owner_request)
        assert entered.wait(timeout=1)
        plan = search_service.SearchPlan(
            decision=search_service.SearchDecision("search", "current", "same query"),
            queries=("same query",),
            total_budget_seconds=0.1,
        )
        started = time.monotonic()
        result = search_service.execute_search_plan(service.search, plan)
        elapsed = time.monotonic() - started
        assert elapsed < 0.3
        assert result.response.error_type == "timeout"
        release.set()
        assert owner.result(timeout=1).ok is True

    assert provider.calls == 1
    assert service.search(owner_request).cached is True


def test_search_plan_keeps_successful_evidence_when_another_query_fails_safely():
    def search(request):
        if request.query == "bad":
            raise RuntimeError("provider response with private URL")
        return search_service.SearchResponse(
            ok=True,
            results=(search_service.SearchEvidence("Good", "https://example.test/good", "good"),),
        )

    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "external_fact", "good"),
        queries=("bad", "good"),
        max_results=2,
    )
    result = search_service.execute_search_plan(search, plan)

    assert result.response.ok is True
    assert [item.title for item in result.response.results] == ["Good"]
    assert result.successful_query_count == 1
