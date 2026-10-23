import asyncio
from datetime import datetime, timezone
import time
from types import SimpleNamespace

import httpx
import pytest

from qq_hermes_bridge import page_fetch
from qq_hermes_bridge.search.contracts import Evidence, SearchTurn
from qq_hermes_bridge.search.runtime import SearchRuntime
from qq_hermes_bridge.search.stack import _PageVerifier
from test_page_fetch_module import fetcher
from test_search_runtime_v2_integration import _config


@pytest.mark.parametrize("html, expected", [
    ("<h1>公告</h1><p>明日停服。</p><p>后天恢复。</p>", ("公告", "明日停服。", "后天恢复。")),
    ("<p>Long invented description of the maintenance plan and its scope.</p><p>明日生效。</p>", ("maintenance plan", "明日生效。")),
    ("<p>Go.</p>", ("Go.",)),
])
def test_default_fetch_and_verifier_keep_short_visible_paragraphs(html, expected):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, text=html)

    subject = fetcher(handler)
    result = subject.fetch("https://public.example/notice", "公告", deadline=time.monotonic() + 1)
    assert result.ok and all(text in result.excerpt for text in expected)
    verification = _PageVerifier(subject, "公告")(
        Evidence("notice", "https://public.example/notice", "invented snippet"),
        deadline=time.monotonic() + 1, timeout_seconds=1,
    )
    assert verification.status == "verified"
    assert all(text in verification.excerpt for text in expected)
    assert len(calls) == 2  # One request for each of the two explicit operations.


@pytest.mark.parametrize("html", ["<p> </p>", "<script>hidden</script><style>hidden</style><noscript>hidden</noscript><template>hidden</template><svg>hidden</svg><canvas>hidden</canvas>"])
def test_empty_or_blocked_only_page_remains_empty(html):
    result = fetcher(lambda request: httpx.Response(200, headers={"content-type": "text/html"}, text=html)).fetch(
        "https://public.example/empty", "hidden", deadline=time.monotonic() + 1,
    )
    assert result.error_type == "empty_content" and not result.ok


def test_native_read_url_preserves_short_content_and_excludes_blocked_tags():
    subject = fetcher(lambda request: httpx.Response(
        200, headers={"content-type": "text/html; charset=utf-8"},
        text="<script>invented-hidden</script><p>短句一。</p><p>短句二。</p>",
    ))
    runtime = SearchRuntime(config=_config(), v2_stack=SimpleNamespace(fetcher=subject))
    result = asyncio.run(runtime.read_url_tool(
        SearchTurn("读取公告", "direct", datetime(2026, 10, 23, tzinfo=timezone.utc)),
        "https://public.example/notice", 1,
    ))
    assert result.status == "ok"
    assert all(text in result.rendered_context for text in ("短句一。", "短句二。"))
    assert "invented-hidden" not in result.rendered_context
