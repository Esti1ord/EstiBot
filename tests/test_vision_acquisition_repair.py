"""Synthetic regression cases for slow CDN transfers and shared tool budgets."""
import asyncio
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import image_preprocess, media, media_fetch, ocr_scheduler, vision
from test_reply_to_bot import load_bridge_module


def bridge(monkeypatch):
    b = load_bridge_module()
    monkeypatch.setattr(b, 'OCR_ENABLED', True)
    monkeypatch.setattr(b, 'OCR_EXTERNAL_PROVIDER_ALLOWED', True)
    monkeypatch.setattr(b, 'OCR_INCLUDE_IN_PROMPT', True)
    monkeypatch.setattr(b, 'OCR_PROVIDER', 'custom')
    monkeypatch.setattr(b, 'OCR_MODEL', 'invented')
    monkeypatch.setattr(b, 'OCR_PROVIDER_BASE_URL', 'https://invented.test/v1')
    monkeypatch.setattr(b, 'OCR_API_KEY_ENV', 'INVENTED_KEY')
    monkeypatch.setenv('INVENTED_KEY', 'unused-token')
    monkeypatch.setattr(b, 'ALLOWED_GROUP_IDS', {101})
    return b


@pytest.fixture
def anyio_backend():
    return 'asyncio'


def setup_deep(monkeypatch):
    b = bridge(monkeypatch)
    provider = vision.OpenAICompatibleVisionProvider('https://invented.test', 'invented', 'UNUSED')
    monkeypatch.setattr(b, 'deep_vision_provider', lambda: provider)
    monkeypatch.setattr(b, 'cached_ocr_reference_result', lambda *a, **kw: None)
    monkeypatch.setattr(b, 'store_ocr_reference_result', lambda *a, **kw: None)
    monkeypatch.setattr(b, 'ocr_scheduler_runtime', lambda: ocr_scheduler.OCRScheduler(ocr_scheduler.OCRSchedulerConfig()))
    return b


@pytest.mark.anyio
async def test_downloads_overlap_but_evidence_order_is_preserved(monkeypatch):
    b = setup_deep(monkeypatch)
    started = set()
    both = asyncio.Event()
    refs = [media.MediaRef(0, 'image', 'first'), media.MediaRef(1, 'image', 'second')]
    async def prepare(ref, *a, **kw):
        started.add(ref.index)
        if len(started) == 2:
            both.set()
        await both.wait()
        return image_preprocess.PreparedImage(ref=ref, status='ok', content=b'invented', content_type='image/png'), None, 'policy'
    def recognize(self, images, *, prompt):
        assert [image.ref for image in images] == refs
        return media.MediaRecognition(0, 'image', 'ok', text='invented evidence')
    monkeypatch.setattr(b, 'fetch_and_prepare_ocr_media', prepare)
    monkeypatch.setattr(vision.OpenAICompatibleVisionProvider, 'recognize_images', recognize)
    assert await b.inspect_selected_images(101, refs, 'invented question', 1) == 'invented evidence'


@pytest.mark.anyio
async def test_tool_deadline_cancels_all_downloads_before_provider(monkeypatch):
    b = setup_deep(monkeypatch)
    cancelled = set()
    async def prepare(ref, *a, **kw):
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.add(ref.index)
    monkeypatch.setattr(b, 'fetch_and_prepare_ocr_media', prepare)
    monkeypatch.setattr(vision.OpenAICompatibleVisionProvider, 'recognize_images', lambda *a, **kw: pytest.fail('no image acquired'))
    refs = [media.MediaRef(i, 'image', str(i)) for i in range(2)]
    assert await b.inspect_selected_images(101, refs, 'q', .02) == ''
    assert cancelled == {0, 1}


@pytest.mark.anyio
async def test_tool_deadline_also_covers_provider_queue(monkeypatch):
    b = setup_deep(monkeypatch)
    scheduler = ocr_scheduler.OCRScheduler(ocr_scheduler.OCRSchedulerConfig(provider_limit=1))
    await scheduler._provider_slots.acquire()
    monkeypatch.setattr(b, 'ocr_scheduler_runtime', lambda: scheduler)
    async def prepare(ref, *a, **kw):
        return image_preprocess.PreparedImage(ref=ref, status='ok', content=b'invented', content_type='image/png'), None, 'policy'
    monkeypatch.setattr(b, 'fetch_and_prepare_ocr_media', prepare)
    monkeypatch.setattr(vision.OpenAICompatibleVisionProvider, 'recognize_images', lambda *a, **kw: pytest.fail('queue should expire'))
    assert await b.inspect_selected_images(101, [media.MediaRef(0, 'image', 'one')], 'q', .02) == ''
    scheduler._provider_slots.release()
    assert (await scheduler.run_provider('direct', None, lambda: asyncio.sleep(0, result='free'))).value == 'free'


@pytest.mark.anyio
async def test_runtime_slow_successful_fetch_reaches_preprocess_and_provider(monkeypatch):
    from test_bridge_ocr import load_bridge_module, configure_bridge
    b = load_bridge_module()
    configure_bridge(b)
    now = [100.0]
    scheduler = ocr_scheduler.OCRScheduler(ocr_scheduler.OCRSchedulerConfig(), clock=lambda: now[0])
    monkeypatch.setattr(b, 'runtime_now', lambda: now[0])
    monkeypatch.setattr(b, 'ocr_scheduler_runtime', lambda: scheduler)
    monkeypatch.setattr(b, 'OCR_PREPROCESS_ENABLED', True)
    calls = []
    async def fetch(ref, **kw):
        now[0] += 12
        return media_fetch.MediaFetchResult(ref, 'ok', content=b'invented', content_type='image/png')
    def prepare(fetched, config):
        calls.append('preprocess')
        return image_preprocess.PreparedImage(ref=fetched.ref, status='ok', content=fetched.content, content_type='image/png')
    def recognize(fetched, *, prompt):
        calls.append('provider')
        return media.MediaRecognition(fetched.ref.index, 'image', 'ok', text='invented')
    monkeypatch.setattr(b.image_recovery, 'fetch_image_with_recovery', fetch)
    monkeypatch.setattr(b.image_preprocess, 'prepare_image', prepare)
    result = await b.fetch_and_recognize_one_media(
        media.MediaRef(0, 'image', 'one'), SimpleNamespace(name='test', recognize_image=recognize),
        route='context', scheduled_at=100.0,
    )
    assert result.status == 'ok' and calls == ['preprocess', 'provider']


@pytest.mark.parametrize('tool,args,turn_budget,expected', [
    ('open_images', {'images': [1], 'question': 'q'}, 150, 45),
    ('web_search', {'query': 'invented'}, 150, 22),
    ('open_images', {'images': [1], 'question': 'q'}, 20, 12),
])
def test_agent_image_budget_covers_download_and_inference(tool, args, turn_budget, expected):
    from qq_hermes_bridge import answer_agent
    from test_answer_agent import turn
    responses = iter([turn(calls=[(tool, args)]), turn('answer')])
    budgets = []
    async def complete(*a):
        return next(responses)
    async def execute(name, arguments, timeout):
        budgets.append(timeout)
        return 'invented evidence'
    result = asyncio.run(answer_agent.run([], tools=answer_agent.TOOLS,
        complete=complete, execute=execute, accept=bool, repair=lambda _: 'repair', timeout=turn_budget))
    assert result.text == 'answer'
    assert len(budgets) == 1 and expected - .5 < budgets[0] <= expected


@pytest.mark.anyio
async def test_acquisition_exception_cancels_sibling_downloads(monkeypatch):
    b = setup_deep(monkeypatch)
    started = asyncio.Event()
    cancelled = asyncio.Event()
    async def prepare(ref, *a, **kw):
        if ref.index == 0:
            await started.wait()
            raise ValueError('invented preprocessing failure')
        try:
            started.set()
            await asyncio.Event().wait()
        finally:
            cancelled.set()
    monkeypatch.setattr(b, 'fetch_and_prepare_ocr_media', prepare)
    with pytest.raises(ExceptionGroup):
        await b.inspect_selected_images(101, [media.MediaRef(i, 'image', str(i)) for i in range(2)], 'q', 1)
    assert cancelled.is_set()
