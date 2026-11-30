import httpx
import pytest

from qq_hermes_bridge import page_fetch
from qq_hermes_bridge.search.contracts import SearchRequest
from qq_hermes_bridge.search.providers import anysearch, deepseek, searxng, tavily
from test_deepseek_search import config


@pytest.mark.parametrize('adapter,role', [(tavily.TavilyProvider, 'primary'), (anysearch.AnySearchProvider, 'assist'),
                                          (searxng.SearxngProvider, 'fallback'), (deepseek.DeepSeekProvider, 'deepseek')])
def test_stream_stops_before_decoding_oversized_search_response(adapter, role, monkeypatch):
    closed = []

    class HugeBody(httpx.SyncByteStream):
        def __iter__(self):
            yield b' ' * page_fetch.MAX_SEARCH_RESPONSE_BYTES
            yield b' '
            pytest.fail('read beyond response cap')

        def close(self):
            closed.append(True)

    cfg = config()
    route = getattr(cfg, role)
    if route.api_key_env:
        monkeypatch.setenv(route.api_key_env, 'synthetic-value')
    transport = httpx.MockTransport(lambda request: httpx.Response(200, stream=HugeBody()))
    response = adapter(cfg, route=route, transport=transport).search(SearchRequest('public topic'))
    assert not response.ok and closed == [True]
