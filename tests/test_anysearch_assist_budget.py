import json
from dataclasses import replace

import httpx
import pytest

from test_search_runtime_v2_integration import _config
from qq_hermes_bridge.search.providers import anysearch
from qq_hermes_bridge.search.contracts import SearchRequest


@pytest.mark.parametrize('limit', [1, 8, 20])
def test_assist_limit_controls_normalization_payload_and_results(monkeypatch, limit):
    monkeypatch.setenv('TEST_ANYSEARCH_KEY', 'synthetic')
    config = replace(_config(), candidate_results=20, assist_candidate_results=limit)
    bodies = []
    def handle(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={'result': {'structuredContent': {'results': [
            {'title': f'Result {i}', 'url': f'https://example.com/{i}', 'snippet': 'Public information'}
            for i in range(30)]}}})
    provider = anysearch.AnySearchProvider(config, route=config.assist, transport=httpx.MockTransport(handle))
    request = SearchRequest('public release', max_results=20)
    assert provider.normalize_request(request).max_results == limit
    response = provider.search(request)
    assert bodies[0]['params']['arguments']['max_results'] == limit
    assert response.ok and len(response.results) == limit
