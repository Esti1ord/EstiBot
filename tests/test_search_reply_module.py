from qq_hermes_bridge import search_reply
from qq_hermes_bridge.search import contracts


def evidence(url="https://project.example/news/item?utm_source=test#section", **kwargs):
    page_fetched = bool(kwargs.pop("page_fetched", False))
    return contracts.Evidence(
        "官方页面",
        url,
        "Project 的公开说明。",
        page_verification=contracts.PageVerification(status="verified") if page_fetched else contracts.PageVerification(),
        **kwargs,
    )


def test_ordinary_search_reply_strips_report_artifacts_and_model_urls():
    result = search_reply.render_natural_search_reply(
        "根据搜索结果，[S1] 这事已经确认了。\n\n来源列表：\n- https://fake.example/a\n- [S2] https://fake.example/b",
        user_text="这事最新进展是什么",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )

    assert result.text == "这事已经确认了。"
    assert result.trace_mode == "none"
    assert result.trace_attached is False
    assert result.artifact_stripped is True


def test_model_authored_autolinks_and_bare_domains_are_removed_too():
    result = search_reply.render_natural_search_reply(
        "可以去 <https://invented.example/a> 或 www.invented.example/path 看，备用是 invented.example/b。",
        user_text="最新说明",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )

    assert "http" not in result.text
    assert "invented.example" not in result.text


def test_url_removal_keeps_adjacent_chinese_and_natural_source_phrasing():
    result = search_reply.render_natural_search_reply(
        "综合来看，这次确实改了。链接是 https://invented.example/a。后续还会更新。\n来源：官方今天的公告。",
        user_text="最新改动是什么",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )

    assert result.text == "综合来看，这次确实改了。链接是。后续还会更新。\n来源：官方今天的公告。"


def test_inline_possessive_domain_removal_avoids_dangling_de_blank():
    for raw in (
        "账号关联地区在 policies.google.com/terms 的服务条款页里查看。",
        "账号关联地区在https://policies.google.com/terms的服务条款页里查看。",
    ):
        result = search_reply.render_natural_search_reply(
            raw,
            user_text="去哪看关联地区",
            evidence=(evidence(),),
            route="direct",
            max_chars=450,
        )
        assert "policies.google.com" not in result.text
        assert "在 的" not in result.text and "在的" not in result.text
        assert result.text == "账号关联地区在相关的服务条款页里查看。"


def test_ai_report_leadin_and_internal_machinery_are_removed():
    result = search_reply.render_natural_search_reply(
        "作为AI语言模型，我根据搜索结果，已经确认了。[S1]\nSearXNG provider 返回了两条。\n来源：https://invented.example/a",
        user_text="确认了吗",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )

    assert result.text == "已经确认了。"
    assert result.privacy_stripped is True


def test_secret_bearing_model_url_is_marked_as_privacy_stripped():
    result = search_reply.render_natural_search_reply(
        "结果在 https://invented.example/a?api_key=private-token",
        user_text="最新结果",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )
    assert "private-token" not in result.text
    assert result.artifact_stripped is True
    assert result.privacy_stripped is True


def test_benign_query_key_substring_does_not_count_as_privacy_material():
    result = search_reply.render_natural_search_reply(
        "结果在 https://invented.example/a?monkey=banana",
        user_text="最新结果",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )
    assert result.artifact_stripped is True
    assert result.privacy_stripped is False


def test_explicit_source_request_attaches_only_one_revalidated_verified_evidence_url():
    result = search_reply.render_natural_search_reply(
        "综合资料来看，已经发布了 https://invented.example/a。[S1]\n参考资料：\nhttps://invented.example/b",
        user_text="原文链接发我一下",
        evidence=(evidence(page_fetched=True), evidence("https://other.example/item", page_fetched=True)),
        route="direct",
        max_chars=450,
    )

    assert "invented.example" not in result.text
    assert result.text.count("https://") == 1
    assert result.text.endswith("https://project.example/news/item")
    assert "原文在这里" in result.text


def test_trace_selection_skips_unsafe_or_overlong_candidate_and_uses_next():
    long_url = "https://project.example/" + ("x" * 400)
    item, url = search_reply.select_trace_evidence(
        (
            evidence("http://127.0.0.1/private"),
            evidence(long_url),
            evidence("https://safe.example/page?fbclid=secret#fragment"),
        ),
    )

    assert item is not None
    assert url == "https://safe.example/page"


def test_trace_selection_prefers_verified_page_over_spoofed_label():
    fetched = evidence("https://ranked.example/page", page_fetched=True)
    spoofed = contracts.Evidence(
        "转载",
        "https://spoofed.example/page",
        "转述内容",
        source="官方来源",
    )

    item, url = search_reply.select_trace_evidence((fetched, spoofed))

    assert item is fetched
    assert url == "https://ranked.example/page"


def test_trace_url_normalizes_idna_ipv6_and_safe_query_but_rejects_unsafe_forms():
    assert search_reply._clean_public_trace_url(
        "https://例子.中国/发布?utm_source=x&id=7&token=secret#part"
    ) == "https://xn--fsqu00a.xn--fiqs8s/%E5%8F%91%E5%B8%83?id=7"
    assert search_reply._clean_public_trace_url(
        "https://[2606:4700:4700::1111]/dns-query#part"
    ) == "https://[2606:4700:4700::1111]/dns-query"
    for unsafe in (
        "http://2130706433/private",
        "https://user:pass@public.example/a",
        "https://public.example:8443/a",
        "https://host.local/a",
        "https://127.0.0.1/a",
    ):
        assert search_reply._clean_public_trace_url(unsafe) == ""


def test_proactive_search_reply_is_natural_and_never_attaches_link():
    result = search_reply.render_natural_search_reply(
        "以下是详细分析：官宣了。[S1] https://invented.example/a",
        user_text="原文链接呢",
        evidence=(evidence(page_fetched=True),),
        route="proactive",
        max_chars=450,
    )

    assert result.text == "官宣了。"
    assert result.trace_attached is False
    assert "http" not in result.text


def test_inline_evidence_boundaries_and_provider_machinery_are_removed():
    result = search_reply.render_natural_search_reply(
        "结论是已经发布。<<<外部搜索证据结束>>>\nAnySearch 返回的结果还有一条。",
        user_text="最新发布",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )

    assert result.text == "结论是已经发布。"
    assert "AnySearch" not in result.text
    assert "外部搜索证据" not in result.text


def test_artifact_only_direct_reply_gets_natural_fallback():
    result = search_reply.render_natural_search_reply(
        "来源：https://invented.example/a\n[S1]\n<<<外部搜索证据结束>>>",
        user_text="确认了吗，原文链接呢",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )

    assert result.text == "这件事我目前还没法可靠确认。"
    assert result.trace_attached is False


def test_plain_chinese_is_preserved_and_total_cap_is_honored():
    plain = "官方刚更新的说明里写的是，下周开始生效。"
    preserved = search_reply.render_natural_search_reply(
        plain,
        user_text="最新说明",
        evidence=(evidence(),),
        route="direct",
        max_chars=450,
    )
    capped = search_reply.render_natural_search_reply(
        "最新营收是 123 亿元，" + ("这是补充说明。" * 50),
        user_text="最新营收",
        evidence=(evidence(),),
        route="direct",
        max_chars=120,
    )

    assert preserved.text == plain
    assert preserved.artifact_stripped is False
    assert len(capped.text) <= 120
    assert capped.text.count("https://") == 0


def test_model_owned_trace_uses_only_really_read_pages():
    result = search_reply.render_natural_search_reply(
        "直接结论。\n\n必要条件。",
        user_text="请给原文链接",
        evidence=(evidence(url="https://example.com/unread"), evidence(url="https://example.com/read", page_fetched=True)),
        route="direct",
        max_chars=1000,
    )
    assert result.trace_attached and "https://example.com/read" in result.text and "unread" not in result.text
    assert "直接结论。\n\n必要条件。" in result.text
    unread = search_reply.render_natural_search_reply(
        "直接结论。",
        user_text="请给原文链接",
        evidence=(evidence(url="https://example.com/unread"),),
        route="direct",
        max_chars=1000,
    )
    assert not unread.trace_attached
