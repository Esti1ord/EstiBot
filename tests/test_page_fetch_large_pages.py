import time

import httpx

from qq_hermes_bridge import page_fetch, search_config


def test_default_and_environment_limits_are_consistent(monkeypatch):
    monkeypatch.delenv("WEB_SEARCH_PAGE_FETCH_MAX_BYTES", raising=False)
    assert page_fetch.PageFetchConfig().max_bytes == 5_000_000
    assert search_config.load_search_config().page_fetch_max_bytes == 5_000_000
    for configured, expected in [(8_000_000, 8_000_000), (20_000_000, 10_000_000)]:
        monkeypatch.setenv("WEB_SEARCH_PAGE_FETCH_MAX_BYTES", str(configured))
        config = search_config.load_search_config()
        assert config.page_fetch_max_bytes == expected
        assert page_fetch.normalized_page_fetch_config(page_fetch.PageFetchConfig(max_bytes=configured)).max_bytes == expected


def test_fetch_reads_content_after_old_two_megabyte_parser_limit():
    html = "<script>" + "x" * 2_100_000 + "</script><p>Invented late-page zebra migration detail must remain readable.</p>"
    def handler(request):
        return httpx.Response(200, headers={"content-type":"text/html", "content-length":str(len(html))}, text=html)
    def resolver(host, port, *args, **kwargs):
        return [(2,1,6,"",("93.184.216.34",port))]
    fetcher = page_fetch.SafePageFetcher(page_fetch.PageFetchConfig(enabled=True), transport=httpx.MockTransport(handler), resolver=resolver)
    result = fetcher.fetch("https://example.com/large", "zebra", deadline=time.monotonic()+5)
    assert result.ok
    assert "late-page zebra" in result.excerpt
    assert "后续正文未读取" not in result.excerpt
    assert len(result.excerpt) <= 1200
