import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import image_generation
from test_draw_command import GROUP, configure


def test_long_refinement_preserves_complete_prompt(monkeypatch):
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    prompt = '一幅绘本插画，保留所有指定物品及其位置。' * 60
    calls = []
    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        assert 'response_format' not in body
        assert 1400 <= body['max_tokens'] <= 4096
        assert request.extensions['timeout']['read'] <= 30
        return httpx.Response(200, json={'choices': [{'finish_reason': 'stop',
            'message': {'content': prompt}}], 'usage': {'completion_tokens': 1400}})
    route = image_generation.Route('https://provider.test', 'DRAW_TEST_KEY', 'invented')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(handler))
    assert asyncio.run(client.refine(prompt)) == prompt
    assert len(calls) == 1


@pytest.mark.parametrize('content', ['', '部分提示词', '看似完整的提示词'])
def test_truncated_prompt_is_classified_without_retry_or_generation(monkeypatch, content):
    bridge, event = configure(monkeypatch)
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    calls, usage, stats = [], [], []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={'choices': [{'finish_reason': 'length',
            'message': {'content': content}}], 'usage': {'completion_tokens': 4096}})
    route = image_generation.Route('https://provider.test', 'DRAW_TEST_KEY', 'invented')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(handler))
    monkeypatch.setattr(bridge, 'DRAW_CLIENT', client)
    monkeypatch.setattr(image_generation.model_usage, 'record', lambda *a, **kw: usage.append(kw))
    monkeypatch.setattr(bridge, 'emit_perf_stat', lambda *a, **kw: stats.append(kw) if a[0] == 'draw_command' else None)
    async def send(*args):
        return {'status': 'ok', 'data': {'message_id': 905}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        result = json.loads(bridge.submit_draw_tool(event, {'description': '绘本插画'}, epoch=0))
        assert result['status'] == 'accepted'
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert not bridge.DRAW_QUOTA.pending
        assert await bridge.DRAW_QUOTA.used(event['user_id']) == 0
    asyncio.run(run())
    assert calls == ['/v1/chat/completions']
    assert stats[-1]['reason'] == 'prompt_unavailable'
    assert stats[-1]['error_stage'] == 'prompt_truncated'
    assert usage[-1]['response_classifier'](None) == 'invalid'
    assert image_generation.image_diagnostics.safe_fields(usage[-1]['diagnostics'])['image_error_stage'] == 'prompt_truncated'
