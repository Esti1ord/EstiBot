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
        ("2026 英雄联盟 MSI 决赛谁打谁", "search", "event_schedule"),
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


def test_tiered_provider_runs_primary_and_assist_with_distinct_bounds_and_skips_fallback():
    calls = []

    class Provider:
        def __init__(self, name, result):
            self.name = name
            self.identity = (name, name)
            self.result = result

        def search(self, request):
            calls.append((self.name, request.max_results, request.timeout_seconds))
            return self.result

    evidence = lambda title: search_service.SearchEvidence(
        title=title, url=f"https://{title}.example.test/item", snippet="usable",
    )
    primary = Provider("tavily", search_service.SearchResponse(
        ok=True,
        results=(evidence("primary"),),
        stage_summary=search_service.SearchStageSummary(
            tavily_basic_credit_equivalent_attempts=1,
        ),
    ))
    assist = Provider("anysearch", search_service.SearchResponse(ok=True, results=(evidence("assist"),)))
    fallback = Provider("searxng", search_service.SearchResponse(ok=True, results=(evidence("fallback"),)))
    provider = search_service.TieredSearchProvider(
        primary, assist, fallback, assist_max_results=6,
    )

    response = provider.search(search_service.SearchRequest("topic", max_results=20, timeout_seconds=1))

    assert response.ok is True
    assert {item.title for item in response.results} == {"primary", "assist"}
    assert sorted((name, count) for name, count, _ in calls) == [
        ("anysearch", 6), ("tavily", 20),
    ]
    assert all(0 < timeout <= 1 for _, _, timeout in calls)
    assert response.stage_summary.primary_attempts == 1
    assert response.stage_summary.assist_attempts == 1
    assert response.stage_summary.fallback_attempts == 0
    assert response.stage_summary.primary_outcome == "ok"
    assert response.stage_summary.assist_outcome == "ok"
    assert response.stage_summary.tavily_basic_credit_equivalent_attempts == 1
    assert "tavily" not in repr(response)


def test_tiered_provider_uses_fallback_only_after_primary_and_assist_have_no_evidence():
    calls = []

    class Provider:
        def __init__(self, name, response):
            self.name = name
            self.identity = (name, name)
            self.response = response

        def search(self, request):
            calls.append(self.name)
            return self.response

    failed = search_service.SearchResponse(ok=False, error_type="authentication_required")
    fallback_result = search_service.SearchResponse(ok=True, results=(
        search_service.SearchEvidence(
            title="local", url="https://local.example.test/item", snippet="usable",
        ),
    ))
    provider = search_service.TieredSearchProvider(
        Provider("tavily", search_service.SearchResponse(
            ok=False,
            error_type="http_error",
            stage_summary=search_service.SearchStageSummary(
                tavily_basic_credit_equivalent_attempts=1,
            ),
        )),
        Provider("anysearch", failed),
        Provider("searxng", fallback_result),
    )

    response = provider.search(search_service.SearchRequest("topic", timeout_seconds=1))

    assert response.ok is True
    assert [item.title for item in response.results] == ["local"]
    assert calls.count("tavily") == calls.count("anysearch") == calls.count("searxng") == 1
    assert response.stage_summary.primary_attempts == 1
    assert response.stage_summary.assist_attempts == 1
    assert response.stage_summary.fallback_attempts == 1
    assert response.stage_summary.fallback_outcome == "ok"
    assert response.stage_summary.tavily_basic_credit_equivalent_attempts == 1


def test_tiered_provider_keeps_late_tavily_credit_attempt_while_returning_timeout():
    class Provider:
        def __init__(self, name, credit_attempts=0):
            self.name = name
            self.identity = (name, name)
            self.credit_attempts = credit_attempts

        def search(self, request):
            time.sleep(float(request.timeout_seconds or 0) + 0.01)
            return search_service.SearchResponse(
                ok=False,
                error_type="timeout",
                stage_summary=search_service.SearchStageSummary(
                    tavily_basic_credit_equivalent_attempts=self.credit_attempts,
                ),
            )

    provider = search_service.TieredSearchProvider(
        Provider("tavily", 1),
        Provider("anysearch"),
    )

    response = provider.search(search_service.SearchRequest("topic", timeout_seconds=0.05))

    assert response.error_type == "timeout"
    assert response.stage_summary.primary_outcome == "timeout"
    assert response.stage_summary.assist_outcome == "timeout"
    assert response.stage_summary.tavily_basic_credit_equivalent_attempts == 1


def test_search_response_stage_summary_is_repr_and_equality_safe():
    baseline = search_service.SearchResponse(ok=False, error_type="timeout")
    instrumented = search_service.SearchResponse(
        ok=False,
        error_type="timeout",
        stage_summary=search_service.SearchStageSummary(
            primary_attempts=4,
            tavily_basic_credit_equivalent_attempts=4,
            stop_reason="budget_exhausted",
        ),
    )

    assert baseline == instrumented
    assert "primary_attempts" not in repr(instrumented)
    assert "credit" not in repr(instrumented)


@pytest.mark.parametrize("successful_role", ["tavily", "anysearch"])
def test_tiered_provider_keeps_partial_success_in_both_directions(successful_role):
    calls = []

    class Provider:
        def __init__(self, name):
            self.name = name
            self.identity = (name, name)

        def search(self, request):
            calls.append(self.name)
            if self.name != successful_role:
                return search_service.SearchResponse(ok=False, error_type="http_error")
            return search_service.SearchResponse(ok=True, results=(
                search_service.SearchEvidence(
                    title=self.name,
                    url=f"https://{self.name}.example.test/item",
                    snippet="usable",
                ),
            ))

    class Fallback:
        name = "searxng"
        identity = ("searxng", "local")

        def search(self, request):
            raise AssertionError("fallback must not run after either active role succeeds")

    provider = search_service.TieredSearchProvider(
        Provider("tavily"), Provider("anysearch"), Fallback(),
    )

    response = provider.search(search_service.SearchRequest("topic", timeout_seconds=1))

    assert response.ok is True
    assert [item.title for item in response.results] == [successful_role]
    assert sorted(calls) == ["anysearch", "tavily"]


def test_tiered_provider_shares_deadline_and_reaps_role_threads():
    seen_timeouts = []

    class SlowProvider:
        def __init__(self, name):
            self.name = name
            self.identity = (name, name)

        def search(self, request):
            seen_timeouts.append(request.timeout_seconds)
            time.sleep(request.timeout_seconds)
            return search_service.SearchResponse(ok=False, error_type="timeout")

    provider = search_service.TieredSearchProvider(
        SlowProvider("tavily"), SlowProvider("anysearch"),
    )
    started = time.monotonic()
    response = provider.search(search_service.SearchRequest("topic", timeout_seconds=0.08))
    elapsed = time.monotonic() - started

    assert response == search_service.SearchResponse(ok=False, error_type="timeout")
    assert 0.06 <= elapsed < 0.2
    assert len(seen_timeouts) == 2
    assert all(0 < timeout <= 0.08 for timeout in seen_timeouts)
    assert not any(thread.name.startswith("web-search-tier") for thread in threading.enumerate())


def test_tiered_provider_deduplicates_route_identity_across_roles():
    class Provider:
        name = "same"
        identity = ("same", "route")

        def search(self, request):
            raise AssertionError("not needed")

    provider = search_service.TieredSearchProvider(Provider(), Provider(), Provider())

    assert provider.provider_count == 1


def test_explicit_search_directive_is_not_sent_as_part_of_the_subject():
    assert search_service.decide_search("帮我搜一下 OpenAI 最新消息").query == "OpenAI 最新消息"
    assert search_service.decide_search("search for python programming language").query == "python programming language"
    assert search_service.decide_search("查一下").action == "clarify"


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


def test_event_schedule_plan_adds_date_official_and_english_complements():
    plan = search_service.build_search_plan(
        "搜一下2026英雄联盟MSI决赛对阵",
        max_results=5,
        candidate_results=20,
        today=date(2026, 7, 12),
    )

    rendered = "\n".join(plan.queries)
    assert plan.decision.reason == "event_schedule"
    assert len(plan.queries) == 4
    assert "2026-07-12" in rendered
    assert "官方 赛程 对阵" in rendered
    assert "MSI final matchup schedule official July 12 2026" in rendered
    assert plan.max_results == 5
    assert plan.candidate_results == 20


def test_short_lived_subject_memory_resolves_only_same_group_and_user_followups():
    clock = [100.0]
    memory = search_service.SearchSubjectMemory(
        ttl_seconds=60,
        now_fn=lambda: clock[0],
        today_fn=lambda: date(2026, 7, 12),
    )
    subject = "搜一下2026英雄联盟MSI决赛对阵 QQ: 123456789"

    assert memory.remember(1, 2, subject) is True
    resolved, inherited = memory.resolve(1, 2, "今天的呢")
    assert inherited is True
    assert resolved == "2026英雄联盟MSI决赛对阵 2026-07-12"
    assert "123456789" not in resolved
    assert memory.resolve(1, 3, "今天的呢") == ("今天的呢", False)
    assert memory.resolve(9, 2, "今天的呢") == ("今天的呢", False)
    clock[0] = 161.0
    assert memory.resolve(1, 2, "今天的呢") == ("今天的呢", False)


def test_subject_memory_is_bounded_and_non_search_turn_breaks_continuity():
    memory = search_service.SearchSubjectMemory(ttl_seconds=60, max_entries=1, now_fn=lambda: 100.0)
    assert memory.remember(1, 2, "2026 MSI 决赛对阵") is True
    assert memory.remember(1, 3, "2026 LPL 决赛对阵") is True
    assert memory.resolve(1, 2, "今天的呢") == ("今天的呢", False)
    assert memory.remember(1, 3, "哈哈") is False
    assert memory.resolve(1, 3, "今天的呢") == ("今天的呢", False)


def test_explicit_high_risk_search_keeps_strict_reason():
    decision = search_service.decide_search("搜一下这家公司2026年营收")
    assert decision.action == "search"
    assert decision.reason == "high_risk_metric"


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
                stage_summary=search_service.SearchStageSummary(
                    primary_attempts=1,
                    primary_outcome="ok",
                    tavily_basic_credit_equivalent_attempts=1,
                ),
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
    assert first.stage_summary.primary_attempts == 1
    assert second.stage_summary.primary_attempts == 0
    assert second.stage_summary.primary_outcome == "cache_hit"
    assert second.stage_summary.tavily_basic_credit_equivalent_attempts == 0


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


def test_search_plan_executes_concurrently_unifies_ranking_and_deduplicates_urls():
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
    assert [item.title for item in result.response.results] == ["Unique", "Duplicate", "Last"]
    assert result.planned_query_count == 2
    assert result.completed_query_count == 2
    assert result.successful_query_count == 2
    assert result.response.cached is False


def test_search_plan_enforces_one_overall_budget_normalizes_timeout_and_reaps_workers():
    release = threading.Event()

    def search(request):
        completed = release.wait(timeout=request.timeout_seconds)
        if not completed:
            return search_service.SearchResponse(
                ok=False,
                error_type="timeout",
                stage_summary=search_service.SearchStageSummary(
                    primary_attempts=1,
                    primary_outcome="timeout",
                    tavily_basic_credit_equivalent_attempts=1,
                ),
            )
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
    assert result.stage_summary.primary_attempts == 2
    assert result.stage_summary.tavily_basic_credit_equivalent_attempts == 2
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
    owner_request = search_service.SearchRequest("same query", max_results=20)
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


def test_candidate_recall_is_deeper_than_final_prompt_evidence_limit():
    seen_limits = []

    def search(request):
        seen_limits.append(request.max_results)
        return search_service.SearchResponse(
            ok=True,
            results=tuple(
                search_service.SearchEvidence(
                    f"Project event result {index}",
                    f"https://source-{index}.example/item",
                    "Project event current schedule details",
                    published_at="2026-07-12",
                )
                for index in range(12)
            ),
        )

    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "event_schedule", "Project event final"),
        queries=("Project event final",),
        max_results=3,
        candidate_results=12,
    )
    result = search_service.execute_search_plan(search, plan)

    assert seen_limits == [12]
    assert result.response.ok is True
    assert len(result.response.results) == 3


def test_date_pinned_undated_matchup_survives_event_final_ranking():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 2026-07-12",
        ),
        queries=("MSI final matchup schedule official 2026-07-12",),
        max_results=3,
    )
    target = search_service.SearchEvidence(
        "MSI final matchup",
        "https://target.example/item",
        "The final matchup is TeamAlpha vs TeamBeta.",
        date_pinned_retrieval=True,
    )
    generic = tuple(
        search_service.SearchEvidence(
            f"2026 MSI 决赛赛程新闻 {index}",
            f"https://generic-{index}.example/item",
            "2026 MSI 决赛赛程已经公布，更多赛事新闻和介绍。",
        )
        for index in range(5)
    )

    ranked = search_service.rank_search_evidence((*generic, target), plan, today=date(2026, 7, 12))

    assert target in ranked[:3]


def test_english_event_month_name_query_retains_target_date_provenance():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 2026-07-12",
        ),
        queries=("MSI final matchup schedule official July 12 2026",),
        max_results=3,
    )

    def search(_request):
        return search_service.SearchResponse(
            ok=True,
            results=(search_service.SearchEvidence(
                "2026 MSI final matchup",
                "https://example.test/item",
                "The final matchup is TeamAlpha vs TeamBeta.",
            ),),
        )

    result = search_service.execute_search_plan(search, plan)

    assert result.response.ok is True
    assert result.response.results[0].date_pinned_retrieval is True


def test_provider_ensemble_runs_concurrently_and_keeps_partial_success():
    entered = threading.Barrier(2)
    seen_timeouts = []

    class Provider:
        def __init__(self, name, response):
            self.name = name
            self.response = response

        def search(self, request):
            seen_timeouts.append(request.timeout_seconds)
            entered.wait(timeout=1)
            return self.response

    ensemble = search_service.EnsembleSearchProvider((
        Provider("anysearch", search_service.SearchResponse(
            ok=True,
            results=(search_service.SearchEvidence("Good", "https://one.example.test/news", "useful details"),),
        )),
        Provider("searxng", search_service.SearchResponse(ok=False, error_type="http_status")),
    ))

    response = ensemble.search(search_service.SearchRequest("latest", timeout_seconds=0.5))

    assert response.ok is True
    assert [item.title for item in response.results] == ["Good"]
    assert response.results[0].provider_ids == ("anysearch",)
    assert len(seen_timeouts) == 2
    assert all(0 < timeout <= 0.5 for timeout in seen_timeouts)


def test_provider_ensemble_enforces_one_budget_and_reaps_threads():
    class SlowProvider:
        def __init__(self, name):
            self.name = name

        def search(self, request):
            time.sleep(request.timeout_seconds)
            return search_service.SearchResponse(ok=False, error_type="timeout")

    ensemble = search_service.EnsembleSearchProvider((SlowProvider("one"), SlowProvider("two")))
    started = time.monotonic()
    response = ensemble.search(search_service.SearchRequest("latest", timeout_seconds=0.08))
    elapsed = time.monotonic() - started

    assert response == search_service.SearchResponse(ok=False, error_type="timeout")
    assert 0.06 <= elapsed < 0.2
    assert not any(thread.name.startswith("web-search-provider") for thread in threading.enumerate())


def test_plan_and_provider_fanout_share_budget_and_run_concurrently():
    entered = threading.Barrier(4)
    seen_timeouts = []
    lock = threading.Lock()

    class Provider:
        def __init__(self, name):
            self.name = name

        def search(self, request):
            with lock:
                seen_timeouts.append(request.timeout_seconds)
            entered.wait(timeout=1)
            time.sleep(0.02)
            return search_service.SearchResponse(
                ok=True,
                results=(search_service.SearchEvidence(
                    f"{self.name} {request.query}",
                    f"https://{self.name}.example.test/{request.query[-1]}",
                    "relevant factual detail with date and scope",
                ),),
            )

    ensemble = search_service.EnsembleSearchProvider((Provider("one"), Provider("two")))
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "release"),
        queries=("release one", "release two"),
        max_results=4,
        total_budget_seconds=0.3,
    )

    started = time.monotonic()
    result = search_service.execute_search_plan(ensemble.search, plan)
    elapsed = time.monotonic() - started

    assert result.response.ok is True
    assert len(seen_timeouts) == 4
    assert all(0 < timeout <= 0.3 for timeout in seen_timeouts)
    assert elapsed < 0.15
    assert not any(
        thread.name.startswith(("web-search-plan", "web-search-provider"))
        for thread in threading.enumerate()
    )


def test_ranker_balances_relevance_freshness_authority_independence_and_completeness():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "OpenAI latest release"),
        queries=("OpenAI latest release", "OpenAI official latest news"),
        max_results=5,
        category="news",
    )
    candidates = (
        search_service.SearchEvidence(
            "OpenAI latest release notes",
            "https://openai.com/news/latest-release",
            "OpenAI published the current release with detailed changes and availability information.",
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "OpenAI release archive",
            "https://openai.com/news/old-release",
            "An older OpenAI release with detailed notes and historical information.",
            published_at="2022-01-01",
        ),
        search_service.SearchEvidence(
            "OpenAI latest release roundup",
            "https://aggregator.example.test/topic/openai-release",
            "A fresh aggregation of the same announcement with enough summary text for comparison.",
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "Unrelated fresh football release",
            "https://sports.example.test/news/release",
            "Fresh but unrelated sports reporting with a long and complete summary for testing.",
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "OpenAI release",
            "https://independent.example.test/report/openai",
            "Independent reporting confirms the release date and principal availability details.",
            published_at="2026-07-10",
        ),
    )

    ranked = search_service.rank_search_evidence(candidates, plan, today=date(2026, 7, 11))

    titles = [item.title for item in ranked]
    assert titles[0] == "OpenAI latest release notes"
    assert titles.index("OpenAI release archive") > titles.index("OpenAI release")
    assert titles.index("Unrelated fresh football release") > titles.index("OpenAI release")
    assert titles.index("OpenAI latest release roundup") > titles.index("OpenAI latest release notes")


def test_ranker_deduplicates_tracking_urls_merges_provenance_and_is_stable():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "external_fact", "Project fact"),
        queries=("Project fact", "Project official original source"),
        max_results=3,
    )
    candidates = (
        search_service.SearchEvidence(
            "Project fact",
            "https://project.example.test/report?utm_source=one&fbclid=x#section",
            "Short",
            provider_ids=("anysearch",),
            provider_rank=2,
        ),
        search_service.SearchEvidence(
            "Project fact report",
            "https://project.example.test/report",
            "A much more complete description of the same project fact and its original scope.",
            published_at="2026-07-01",
            provider_ids=("searxng",),
            provider_rank=1,
        ),
        search_service.SearchEvidence(
            "Independent Project fact",
            "https://independent.example.test/report/project",
            "Independent description of the project fact with useful context.",
            published_at="2026-07-02",
        ),
    )

    first = search_service.rank_search_evidence(candidates, plan, today=date(2026, 7, 11))
    second = search_service.rank_search_evidence(candidates, plan, today=date(2026, 7, 11))

    assert first == second
    assert len(first) == 2
    merged = next(item for item in first if "project.example.test" in item.url)
    assert merged.provider_ids == ("anysearch", "searxng")
    assert "much more complete" in merged.snippet


def test_ranker_is_provider_order_independent_on_equal_quality():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "external_fact", "Project release"),
        queries=("Project release",),
        max_results=3,
    )
    candidates = (
        search_service.SearchEvidence(
            "Project release alpha",
            "https://alpha.example.test/release",
            "Project release details with scope date and availability.",
            published_at="2026-07-10",
        ),
        search_service.SearchEvidence(
            "Project release beta",
            "https://beta.example.test/release",
            "Project release details with scope date and availability.",
            published_at="2026-07-10",
        ),
    )

    forward = search_service.rank_search_evidence(candidates, plan, today=date(2026, 7, 11))
    reverse = search_service.rank_search_evidence(tuple(reversed(candidates)), plan, today=date(2026, 7, 11))

    assert [item.url for item in forward] == [item.url for item in reverse]


def test_ranker_handles_chinese_relevance_and_does_not_reward_repeated_filler():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "volatile", "上海今天暴雨预警"),
        queries=("上海今天暴雨预警", "上海暴雨预警 官方"),
        max_results=3,
        category="news",
    )
    candidates = (
        search_service.SearchEvidence(
            "上海暴雨预警更新",
            "https://weather.example.test/news/shanghai",
            "上海气象部门今天更新暴雨预警，说明影响区域和预计持续时间。",
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "上海今天暴雨预警",
            "https://filler.example.test/news/shanghai",
            "垃圾" * 200,
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "北京晴天预报",
            "https://unrelated.example.test/news/beijing",
            "北京今天晴朗，气象部门发布高温提示。",
            published_at="2026-07-11",
        ),
    )

    ranked = search_service.rank_search_evidence(candidates, plan, today=date(2026, 7, 11))

    assert ranked[0].url == "https://weather.example.test/news/shanghai"
    assert ranked.index(candidates[2]) > ranked.index(candidates[0])


def test_ranker_rejects_spoofed_authority_and_far_future_freshness():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "OpenAI release"),
        queries=("OpenAI release", "OpenAI official latest release"),
        max_results=4,
        category="news",
    )
    official = search_service.SearchEvidence(
        "OpenAI release",
        "https://openai.com/release/current",
        "OpenAI release details with availability scope and current status.",
        published_at="2026-07-11",
    )
    spoofed = search_service.SearchEvidence(
        "OpenAI release",
        "https://openai.attacker.example/release/current",
        "OpenAI release details with availability scope and current status.",
        published_at="2026-07-11",
    )
    far_future = search_service.SearchEvidence(
        "OpenAI release",
        "https://future.example.test/release/current",
        "OpenAI release details with availability scope and current status.",
        published_at="2099-01-01",
    )
    unknown_date = search_service.SearchEvidence(
        "OpenAI release",
        "https://undated.example.test/release/current",
        "OpenAI release details with availability scope and current status.",
    )

    ranked = search_service.rank_search_evidence(
        (spoofed, far_future, unknown_date, official),
        plan,
        today=date(2026, 7, 11),
    )

    assert ranked.index(official) < ranked.index(spoofed)
    assert ranked.index(unknown_date) < ranked.index(far_future)


def test_domain_diversity_does_not_displace_clearly_better_official_pages():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "Project release availability"),
        queries=("Project release availability", "Project official release"),
        max_results=2,
        category="news",
    )
    candidates = (
        search_service.SearchEvidence(
            "Project release availability",
            "https://project.com/release/version",
            "Project release availability, supported regions, rollout date, and version details.",
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "Project release region availability",
            "https://project.com/docs/availability",
            "Project release region availability and rollout scope from the official documentation.",
            published_at="2026-07-11",
        ),
        search_service.SearchEvidence(
            "Technology digest",
            "https://digest.example.test/topic/project",
            "A general technology digest that briefly mentions an unspecified project release.",
            published_at="2026-07-11",
        ),
    )

    ranked = search_service.rank_search_evidence(candidates, plan, today=date(2026, 7, 11))

    assert {item.url for item in ranked[:2]} == {
        "https://project.com/release/version",
        "https://project.com/docs/availability",
    }


def test_high_risk_assessment_accepts_original_source_or_two_independent_sources():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收"),
        queries=("Project 营收",),
    )
    official = search_service.SearchEvidence(
        "Project annual report",
        "https://project.example/report/annual",
        "Project 公布了年度营收和统计口径。",
    )
    two_sources = (
        search_service.SearchEvidence("报道一", "https://news-one.example/a", "Project 营收数据和统计口径。"),
        search_service.SearchEvidence("报道二", "https://news-two.example/b", "Project 营收数据和统计口径。"),
    )

    assert search_service.assess_search_evidence((official,), plan).status == "sufficient"
    assert search_service.assess_search_evidence(two_sources, plan).status == "sufficient"
    assert search_service.assess_search_evidence(two_sources[:1], plan).status == "insufficient"


def test_high_risk_assessment_does_not_trust_provider_source_label_as_authority():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收"),
        queries=("Project 营收",),
    )
    spoofed_label = search_service.SearchEvidence(
        "Project 营收转述",
        "https://random-news.example/post",
        "Project 营收据称有所增长，但没有原始报告。",
        source="Project 官方权威来源",
    )

    assessment = search_service.assess_search_evidence((spoofed_label,), plan)

    assert assessment.status == "insufficient"
    assert assessment.original_source_count == 0


def test_ranker_overwrites_provider_forged_original_source_flag():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收"),
        queries=("Project 营收",),
    )
    spoofed = search_service.SearchEvidence(
        "Project 营收转述",
        "https://random-news.example/post",
        "没有原始报告的二手说法。",
        source="Project 官方来源",
        original_source=True,
    )

    ranked = search_service.rank_search_evidence((spoofed,), plan)

    assert ranked[0].original_source is False


def test_current_assessment_requires_dated_recent_evidence():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "Project 最新发布"),
        queries=("Project 最新发布",),
        category="news",
    )
    undated = search_service.SearchEvidence("Project 发布", "https://example.test/a", "Project 发布了更新。")
    recent = search_service.SearchEvidence(
        "Project 发布",
        "https://example.test/a",
        "Project 发布了更新。",
        published_at="2026-07-11",
    )

    assert search_service.assess_search_evidence((undated,), plan, today=date(2026, 7, 12)).reason == "current_needs_recent_evidence"
    assert search_service.assess_search_evidence((recent,), plan, today=date(2026, 7, 12)).status == "sufficient"


def test_current_assessment_accepts_complete_date_in_bounded_evidence_but_not_year_or_version():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "current", "Project 最新发布"),
        queries=("Project 最新发布",),
        category="news",
    )
    dated_snippet = search_service.SearchEvidence(
        "Project 发布",
        "https://example.test/a",
        "Project 已在 2026年7月11日 发布更新。",
    )
    bare_year = search_service.SearchEvidence(
        "Project 2026 edition",
        "https://example.test/b",
        "Project version 7.11 is now available.",
    )

    assert search_service.assess_search_evidence(
        (dated_snippet,), plan, today=date(2026, 7, 12),
    ).status == "sufficient"
    assert search_service.assess_search_evidence(
        (bare_year,), plan, today=date(2026, 7, 12),
    ).status == "insufficient"


def test_event_assessment_infers_safe_month_day_and_allows_qualified_current_answer():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 英雄联盟 MSI 决赛对阵",
        ),
        queries=("2026 英雄联盟 MSI 决赛对阵", "MSI final matchup schedule official 2026"),
    )
    current_matchup = search_service.SearchEvidence(
        "2026 MSI 决赛对阵",
        "https://esports-news.example/item",
        "7月12日的决赛由 Team Alpha 对阵 Team Beta。",
    )

    assessment = search_service.assess_search_evidence(
        (current_matchup,), plan, today=date(2026, 7, 12),
    )

    assert assessment.status == "qualified"
    assert assessment.reason == "current_event_single_source"
    assert assessment.recent_source_count == 1


def test_event_assessment_accepts_strong_matchup_from_date_pinned_retrieval_only():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 2026-07-12",
        ),
        queries=("MSI final matchup schedule official 2026-07-12",),
    )
    undated_matchup = search_service.SearchEvidence(
        "2026 MSI 决赛对阵",
        "https://esports-news.example/item",
        "MSI final matchup is TeamAlpha vs TeamBeta.",
        date_pinned_retrieval=True,
    )

    assessment = search_service.assess_search_evidence(
        (undated_matchup,), plan, today=date(2026, 7, 12),
    )

    assert assessment.status == "qualified"
    assert assessment.reason == "current_event_single_source"


def test_unrelated_page_dates_do_not_poison_date_pinned_matchup_claim():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 2026-07-12",
        ),
        queries=("MSI final matchup schedule official 2026-07-12",),
    )
    enriched = search_service.SearchEvidence(
        "2026 MSI final matchup",
        "https://example.test/item",
        "The final matchup is TeamAlpha vs TeamBeta.",
        page_excerpt="An older semifinal article was updated on 2026-07-09.",
        date_pinned_retrieval=True,
    )

    assert search_service._event_evidence_matches_target(
        enriched, plan, date(2026, 7, 12),
    ) is True


def test_date_pinned_matchup_without_event_identity_remains_insufficient():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 2026-07-12",
        ),
        queries=("MSI final matchup schedule official 2026-07-12",),
    )
    unrelated = search_service.SearchEvidence(
        "Another tournament final",
        "https://unrelated.example/item",
        "The final matchup is TeamAlpha vs TeamBeta.",
        date_pinned_retrieval=True,
    )

    assessment = search_service.assess_search_evidence(
        (unrelated,), plan, today=date(2026, 7, 12),
    )

    assert assessment.status == "insufficient"
    assert assessment.reason == "current_event_needs_target_date"


def test_provider_cannot_spoof_date_pinned_retrieval_provenance():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 2026-07-12",
        ),
        queries=("MSI final matchup",),
        max_results=3,
    )

    def search(_request):
        return search_service.SearchResponse(
            ok=True,
            results=(search_service.SearchEvidence(
                "2026 MSI 决赛对阵",
                "https://untrusted.example/item",
                "MSI final matchup is TeamAlpha vs TeamBeta.",
                date_pinned_retrieval=True,
            ),),
        )

    result = search_service.execute_search_plan(search, plan)
    assessment = search_service.assess_search_evidence(
        result.response.results, plan, today=date(2026, 7, 12),
    )

    assert result.response.results[0].date_pinned_retrieval is False
    assert assessment.status == "insufficient"
    assert assessment.reason == "current_event_needs_target_date"


def test_event_assessment_keeps_material_matchup_conflicts_strict():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵",
        ),
        queries=("2026 MSI 决赛对阵",),
    )
    first = search_service.SearchEvidence(
        "2026 MSI 决赛对阵", "https://one.example/item", "7月12日决赛是 HLE vs BLG。",
    )
    second = search_service.SearchEvidence(
        "2026 MSI 决赛对阵", "https://two.example/item", "7月12日决赛是 T1 vs G2。",
    )

    assessment = search_service.assess_search_evidence(
        (first, second), plan, today=date(2026, 7, 12),
    )

    assert assessment.status == "conflicting"
    assert assessment.reason == "event_matchup_conflict"


def test_event_assessment_does_not_treat_other_match_days_as_today_or_as_conflict():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision(
            "search", "event_schedule", "2026 MSI 决赛对阵 今天的呢",
        ),
        queries=("2026 MSI 决赛对阵 2026-07-12",),
    )
    earlier = search_service.SearchEvidence(
        "2026 MSI 赛程", "https://one.example/item", "7月9日 HLE 打 BLG。",
    )
    today_match = search_service.SearchEvidence(
        "2026 MSI 决赛对阵", "https://two.example/item", "7月12日 T1 vs G2。",
    )

    earlier_only = search_service.assess_search_evidence(
        (earlier,), plan, today=date(2026, 7, 12),
    )
    mixed = search_service.assess_search_evidence(
        (earlier, today_match), plan, today=date(2026, 7, 12),
    )

    assert earlier_only.status == "insufficient"
    assert earlier_only.reason == "current_event_needs_target_date"
    assert mixed.status == "qualified"
    assert mixed.reason == "current_event_single_source"


def test_month_day_inference_rejects_stale_or_version_shaped_text():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "event_schedule", "Project 决赛对阵"),
        queries=("Project 决赛对阵",),
    )
    stale = search_service.SearchEvidence(
        "Project 决赛对阵", "https://one.example/item", "1月2日公布过旧赛程。",
    )
    version = search_service.SearchEvidence(
        "Project 决赛对阵", "https://two.example/item", "Project version 7.11 is available.",
    )

    assert search_service.assess_search_evidence((stale,), plan, today=date(2026, 7, 12)).status == "insufficient"
    assert search_service.assess_search_evidence((version,), plan, today=date(2026, 7, 12)).status == "insufficient"


def test_numeric_conflict_requires_same_unit_similar_context_and_independent_domains():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 2026 营收"),
        queries=("Project 2026 营收",),
    )
    first = search_service.SearchEvidence(
        "Project 年度营收",
        "https://one.example/report",
        "Project 2026 年度营收统计口径下的金额为 100万元，范围是中国市场。",
    )
    conflict = search_service.SearchEvidence(
        "Project 年度营收",
        "https://two.example/report",
        "Project 2026 年度营收统计口径下的金额为 200万元，范围是中国市场。",
    )
    different_unit = search_service.SearchEvidence(
        "Project 年度营收",
        "https://three.example/report",
        "Project 2026 年度营收统计口径下的金额为 2亿元，范围是中国市场。",
    )
    unrelated = search_service.SearchEvidence(
        "门票价格",
        "https://four.example/tickets",
        "另一个活动的普通门票价格为 200万元，这只是测试用的无关语境。",
    )

    assert search_service.assess_search_evidence((first, conflict), plan).status == "conflicting"
    assert search_service.assess_search_evidence((first, different_unit), plan).status != "conflicting"
    assert search_service.assess_search_evidence((first, unrelated), plan).status != "conflicting"


def test_numeric_conflict_does_not_treat_ranges_as_point_value_disagreement():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收"),
        queries=("Project 营收",),
    )
    range_value = search_service.SearchEvidence(
        "Project 营收区间",
        "https://one.example/report",
        "Project 年度营收按相同统计口径预计为 100万元～200万元。",
    )
    point_value = search_service.SearchEvidence(
        "Project 营收估计",
        "https://two.example/report",
        "Project 年度营收按相同统计口径预计为 150万元。",
    )

    assert search_service.assess_search_evidence((range_value, point_value), plan).status != "conflicting"


def test_numeric_conflict_requires_matching_year_and_version_scope():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收"),
        queries=("Project 营收",),
    )
    year_2025 = search_service.SearchEvidence(
        "Project 营收",
        "https://one.example/report",
        "Project 2025 年度营收按正式统计口径为 100万元。",
    )
    year_2026 = search_service.SearchEvidence(
        "Project 营收",
        "https://two.example/report",
        "Project 2026 年度营收按正式统计口径为 200万元。",
    )
    version_one = search_service.SearchEvidence(
        "Project 指标",
        "https://three.example/report",
        "Project v1.2 年度营收按正式统计口径为 100万元。",
    )
    version_two = search_service.SearchEvidence(
        "Project 指标",
        "https://four.example/report",
        "Project v2.0 年度营收按正式统计口径为 200万元。",
    )

    assert search_service.assess_search_evidence((year_2025, year_2026), plan).status != "conflicting"
    assert search_service.assess_search_evidence((version_one, version_two), plan).status != "conflicting"


def test_verified_plan_performs_at_most_one_sanitized_followup_and_reassesses():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收 QQ: 123456789"),
        queries=("Project 营收",),
        max_results=5,
        total_budget_seconds=1,
    )
    calls = []

    def search(request):
        calls.append(request.query)
        domain = "one.example" if len(calls) == 1 else "two.example"
        return search_service.SearchResponse(
            ok=True,
            results=(search_service.SearchEvidence("Project 营收", f"https://{domain}/item", "Project 年度营收数据。"),),
        )

    result = search_service.execute_verified_search_plan(search, plan, today=date(2026, 7, 12))

    assert result.followup_attempted is True
    assert len(calls) == 2
    assert "123456789" not in calls[1]
    assert result.assessment is not None
    assert result.assessment.status == "sufficient"


def test_verified_plan_cached_flag_requires_every_contributing_search_to_be_cached():
    plan = search_service.SearchPlan(
        decision=search_service.SearchDecision("search", "high_risk_metric", "Project 营收"),
        queries=("Project 营收",),
        total_budget_seconds=1,
    )
    calls = 0

    def search(request):
        nonlocal calls
        calls += 1
        return search_service.SearchResponse(
            ok=True,
            cached=calls == 1,
            results=(search_service.SearchEvidence(
                "Project 营收",
                f"https://source-{calls}.example/report",
                "Project 年度营收及统计口径。",
            ),),
        )

    result = search_service.execute_verified_search_plan(search, plan)

    assert calls == 2
    assert result.response.cached is False
