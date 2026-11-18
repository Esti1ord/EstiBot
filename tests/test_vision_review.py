import asyncio
import json

import httpx
import pytest

from qq_hermes_bridge import media, media_fetch, vision, vision_review


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.parametrize("raw", [
    None, "bad json", '[]', '{"action":"inspect_images","images":[true],"question":"x"}',
    '{"action":"inspect_images","images":[0],"question":"x"}',
    '{"action":"inspect_images","images":[3],"question":"x"}',
    '{"action":"inspect_images","images":[1],"question":""}',
    '{"action":"inspect_images","images":[1],"question":"x","url":"https://else.test"}',
    '{"action":"answer","group":101}',
])
def test_invalid_decision_never_authorizes_tool(raw):
    assert vision_review.parse_decision(raw, 2) is None


@pytest.mark.anyio
async def test_model_alone_decides_and_no_keyword_forces_deep():
    async def decide(prompt, timeout):
        assert "精确读取密集表格" in prompt
        return '{"action":"answer"}'
    async def inspect(*args):
        pytest.fail("model declined")
    result = await vision_review.review("精确读取密集表格", "已有足够资料", 1, decide=decide, inspect=inspect)
    assert result.status == "not_needed" and result.context == "已有足够资料"


@pytest.mark.anyio
async def test_model_can_inspect_simple_question_and_multiple_images_once():
    calls = []
    async def decide(*args):
        return json.dumps({"action": "inspect_images", "images": [2, 1], "question": "核对变化"})
    async def inspect(ids, focus, timeout):
        calls.append((ids, focus))
        return "新的可见证据"
    result = await vision_review.review("看看", "初读", 2, decide=decide, inspect=inspect)
    assert calls == [((2, 1), "核对变化")]
    assert result.status == "inspected" and "新的可见证据" in result.context
    assert "新的可见证据" not in repr(result)


@pytest.mark.anyio
async def test_tool_failure_preserves_initial_evidence_without_claiming_verification():
    async def decide(*args):
        return '{"action":"inspect_images","images":[1],"question":"核对"}'
    async def inspect(*args):
        raise RuntimeError("private details")
    result = await vision_review.review("问题", "初读", 1, decide=decide, inspect=inspect)
    assert result.status == "inspection_failed"
    assert "初读" in result.context and "不能声称" in result.context
    assert "private details" not in repr(result) + result.context


@pytest.mark.anyio
async def test_cancellation_propagates():
    async def cancelled(*args):
        raise asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        await vision_review.review("q", "", 1, decide=cancelled, inspect=cancelled)


def test_batch_provider_uses_one_request_and_flash_scoped_non_thinking(monkeypatch):
    monkeypatch.setenv("TEST_VISION_KEY", "invented")
    calls = []
    def handler(request):
        body = json.loads(request.content)
        calls.append(body)
        return httpx.Response(200, json={"choices": [{"message": {"content": "可见证据"}}]})
    images = [media_fetch.MediaFetchResult(media.MediaRef(i, "image"), "ok", b"invented", "image/png") for i in range(2)]
    for endpoint, model in [("https://api.deepseek.com", "deepseek-flash"), ("https://relay.test/v1", "gpt-5.6-terra")]:
        provider = vision.OpenAICompatibleVisionProvider(endpoint, model, "TEST_VISION_KEY", transport=httpx.MockTransport(handler))
        assert provider.recognize_images(images, prompt="核对差异").status == "ok"
    assert len(calls) == 2
    assert all(len(c["messages"][0]["content"]) == 3 for c in calls)
    assert calls[0]["thinking"] == {"type": "disabled"}
    assert "thinking" not in calls[1]


def bridge(monkeypatch):
    from test_reply_to_bot import load_bridge_module
    result = load_bridge_module()
    monkeypatch.setattr(result, "OCR_MODEL_REVIEW_ENABLED", True)
    monkeypatch.setattr(result, "OCR_INCLUDE_IN_PROMPT", True)
    monkeypatch.setattr(result, "OCR_ENABLED", True)
    monkeypatch.setattr(result, "OCR_TRIGGER_MODE", "direct_only")
    monkeypatch.setattr(result, "deep_vision_provider", lambda: vision.OpenAICompatibleVisionProvider("https://relay.test", "gpt-5.6-terra", "UNUSED"))
    monkeypatch.setattr(result, "log", lambda *a: None)
    return result


@pytest.mark.anyio
async def test_failed_basic_provider_does_not_invoke_disabled_fallback(monkeypatch):
    b = bridge(monkeypatch)
    monkeypatch.setattr(b, "OCR_FALLBACK_ENABLED", False)
    monkeypatch.setattr(b, "build_ocr_fallback_provider", lambda: pytest.fail("fallback disabled"))
    fetched = media_fetch.MediaFetchResult(media.MediaRef(0, "image"), "ok", b"image")
    result = await b.recognize_image_with_fallback(fetched, vision.MockVisionProvider(status="error"))
    assert result.status == "error"


@pytest.mark.anyio
async def test_runtime_reuses_semantic_task_and_binds_selected_refs(monkeypatch):
    b = bridge(monkeypatch)
    refs = [media.MediaRef(i, "image", file_id=f"image-{i}") for i in range(2)]
    monkeypatch.setattr(b, "media_refs_for_event", lambda *a, **kw: refs)
    monkeypatch.setattr(b, "cached_ocr_reference_result", lambda *a, **kw: None)
    monkeypatch.setattr(b, "direct_text_http_config_for_group", lambda *a: object())
    def planner(prompt, **kw):
        assert "已有DS画面描述" in prompt
        return {"ok": True, "text": '{"action":"inspect_images","images":[2],"question":"核对第二张"}'}
    monkeypatch.setattr(b, "run_text_http_result", planner)
    calls = []
    async def inspect(group, selected, question, timeout):
        calls.append((group, selected, question))
        return "深度结果"
    monkeypatch.setattr(b, "inspect_selected_images", inspect)
    async def semantic():
        return [media.MediaRecognition(0, "image", "ok", text="已有DS画面描述")]
    continuation = asyncio.create_task(semantic())
    async def initial():
        return {"results": [], "_review_semantic_task": continuation}
    result = await b.review_direct_images(101, {"group_id": 101}, {"ocr_task": asyncio.create_task(initial())}, "当前问题", "旧初读")
    assert len(calls) == 1 and calls[0][0] == 101 and calls[0][1] == [refs[1]]
    assert "当前问题" in calls[0][2] and "深度结果" in result


@pytest.mark.anyio
@pytest.mark.parametrize("event,enabled", [({"group_id": 102}, True), ({"group_id": 101, "message_type": "private"}, True), ({"group_id": 101}, False)])
async def test_runtime_scope_and_disabled_are_no_ops(monkeypatch, event, enabled):
    b = bridge(monkeypatch)
    monkeypatch.setattr(b, "OCR_MODEL_REVIEW_ENABLED", enabled)
    monkeypatch.setattr(b, "media_refs_for_event", lambda *a, **kw: pytest.fail("not admitted"))
    assert await b.review_direct_images(101, event, {}, "问题", "原文") == "原文"


@pytest.mark.anyio
async def test_deep_cache_is_scoped_by_group_question_and_images(monkeypatch):
    from qq_hermes_bridge import image_preprocess
    b = bridge(monkeypatch)
    b._ocr_result_cache.clear()
    monkeypatch.setattr(b, "OCR_CACHE_MAX_ENTRIES", 64)
    provider = vision.OpenAICompatibleVisionProvider("https://relay.test", "gpt-5.6-terra", "UNUSED")
    monkeypatch.setattr(b, "deep_vision_provider", lambda: provider)
    prepared_calls, provider_calls = [], []
    async def prepare(ref, *args, **kwargs):
        prepared_calls.append(ref)
        return image_preprocess.PreparedImage(ref=ref, status="ok", content=b"invented", content_type="image/png"), None, "unused"
    def recognize(self, images, *, prompt):
        provider_calls.append(len(images))
        return media.MediaRecognition(images[0].ref.index, "image", "ok", text="核对结果")
    monkeypatch.setattr(b, "fetch_and_prepare_ocr_media", prepare)
    monkeypatch.setattr(vision.OpenAICompatibleVisionProvider, "recognize_images", recognize)
    refs = [media.MediaRef(0, "image", "a"), media.MediaRef(1, "image", "b")]
    assert await b.inspect_selected_images(101, refs, "问题甲", 10) == "核对结果"
    assert await b.inspect_selected_images(101, refs, "问题甲", 10) == "核对结果"
    assert len(provider_calls) == 1 and len(prepared_calls) == 2
    await b.inspect_selected_images(102, refs, "问题甲", 10)
    await b.inspect_selected_images(101, refs, "问题乙", 10)
    await b.inspect_selected_images(101, refs[:1], "问题甲", 10)
    assert provider_calls == [2, 2, 2, 1]


@pytest.mark.anyio
async def test_final_reply_receives_deep_result_before_mocked_send(monkeypatch):
    from test_reply_to_bot import make_reply_event
    b = bridge(monkeypatch)
    monkeypatch.setattr(b, "NATURALNESS_GUARD_ENABLED", False)
    monkeypatch.setattr(b, "MIN_SECONDS_BETWEEN_REPLIES", 0)
    monkeypatch.setattr(b, "direct_text_http_config_for_group", lambda *a: object())
    monkeypatch.setattr(b, "run_text_http_result", lambda *a, **kw: {"ok": True, "text": '{"action":"inspect_images","images":[1],"question":"核对箭头"}'})
    async def inspect(*args):
        return "独立深度证据：箭头由甲指向乙"
    monkeypatch.setattr(b, "inspect_selected_images", inspect)
    async def initial():
        return {"results": [], "media_context": "初读：有两个方框"}
    monkeypatch.setattr(b, "schedule_direct_ocr_for_event", lambda *a, **kw: asyncio.create_task(initial()))
    generated = []
    def generate(prompt, *a, **kw):
        generated.append(str(prompt))
        return "箭头由甲指向乙。"
    monkeypatch.setattr(b, "generate_text_raw", generate)
    sent = []
    async def send(group, message):
        sent.append(message)
        return {"status": "ok", "retcode": 0}
    monkeypatch.setattr(b, "send_group_msg", send)
    class Request:
        async def json(self):
            event = make_reply_event({"qq": "3975680980", "text": "虚构前文"}, text="看看箭头")
            event["message"].append({"type": "image", "data": {"file": "invented.image", "url": "https://image.test/diagram"}})
            return event
    await b.onebot_event(Request())
    await b.wait_reply_worker(975688631)
    assert sent and any("独立深度证据" in prompt for prompt in generated)


@pytest.mark.anyio
@pytest.mark.parametrize('primary_status,error,enabled,expected_calls', [
    ('ok', '', True, ['primary']),
    ('error', 'http_status', True, ['primary', 'fallback']),
    ('error', 'timeout', True, ['primary', 'fallback']),
    ('error', 'timeout', False, ['primary']),
])
async def test_basic_failure_recovery_in_model_owned_mode(monkeypatch, primary_status, error, enabled, expected_calls):
    b = bridge(monkeypatch)
    monkeypatch.setattr(b, 'OCR_FALLBACK_ENABLED', enabled)
    monkeypatch.setattr(b, 'ocr_fallback_shares_primary_transport', lambda: False)
    calls = []
    class Provider:
        name = 'test'
        def __init__(self, phase): self.phase = phase
        def recognize_image(self, fetched, *, prompt):
            calls.append(self.phase)
            status = primary_status if self.phase == 'primary' else 'ok'
            return media.MediaRecognition(0, 'image', status, text='可见文字' if status == 'ok' else '', error=error if status != 'ok' else '')
    monkeypatch.setattr(b, 'build_ocr_fallback_provider', lambda: Provider('fallback'))
    fetched = media_fetch.MediaFetchResult(media.MediaRef(0, 'image'), 'ok', b'invented')
    result = await b.recognize_image_with_fallback(fetched, Provider('primary'))
    assert calls == expected_calls
    assert result.status == ('ok' if primary_status == 'ok' or enabled else 'error')


@pytest.mark.anyio
@pytest.mark.parametrize('mode', ['success', 'http_status', 'timeout', 'both_fail', 'disabled'])
async def test_deep_failure_recovery_reuses_images_prompt_and_deadline(monkeypatch, mode):
    from qq_hermes_bridge import image_preprocess
    b = bridge(monkeypatch)
    b._ocr_result_cache.clear()
    monkeypatch.setattr(b, 'OCR_FALLBACK_ENABLED', mode != 'disabled')
    monkeypatch.setattr(b, 'ocr_fallback_shares_primary_transport', lambda: False)
    primary = vision.OpenAICompatibleVisionProvider('https://primary.test', 'primary', 'UNUSED', timeout=20)
    fallback = vision.OpenAICompatibleVisionProvider('https://backup.test', 'fallback', 'UNUSED', timeout=30, usage_phase='fallback')
    monkeypatch.setattr(b, 'deep_vision_provider', lambda: primary)
    monkeypatch.setattr(b, 'build_ocr_fallback_provider', lambda: fallback)
    fetched, calls = [], []
    async def prepare(ref, *args, **kwargs):
        fetched.append(ref)
        return image_preprocess.PreparedImage(ref=ref, status='ok', content=b'invented', content_type='image/png'), None, 'unused'
    def recognize(self, images, *, prompt):
        calls.append((self, images, prompt))
        ok = mode == 'success' or self.model == 'fallback' and mode != 'both_fail'
        return media.MediaRecognition(images[0].ref.index, 'image', 'ok' if ok else 'error',
                                      text='识别结果' if ok else '', error='' if ok else 'timeout' if mode == 'timeout' else 'http_status')
    monkeypatch.setattr(b, 'fetch_and_prepare_ocr_media', prepare)
    monkeypatch.setattr(vision.OpenAICompatibleVisionProvider, 'recognize_images', recognize)
    refs = [media.MediaRef(0, 'image', 'a'), media.MediaRef(1, 'image', 'b')]
    result = await b.inspect_selected_images(101, refs, '核对两图', 20)
    assert result == ('' if mode in {'both_fail', 'disabled'} else '识别结果')
    assert fetched == refs
    assert len(calls) == (1 if mode in {'success', 'disabled'} else 2)
    if mode != 'disabled': assert 0 < calls[0][0].timeout <= 14
    if len(calls) == 2:
        assert calls[1][0].usage_purpose == 'vision_deep'
        assert calls[1][0].usage_phase == 'fallback'
        assert 0 < calls[1][0].timeout < 20
        assert calls[1][1] is calls[0][1] and calls[1][2] == calls[0][2]


def test_deep_provider_and_status_use_primary_not_fallback_slot(monkeypatch):
    from test_reply_to_bot import load_bridge_module
    b = load_bridge_module()
    for key,value in {'OCR_ENABLED':True, 'OCR_EXTERNAL_PROVIDER_ALLOWED':True, 'OCR_MODEL_REVIEW_ENABLED':True,
                      'OCR_FALLBACK_ENABLED':True,'OCR_PROVIDER':'openai_compatible', 'OCR_MODEL':'primary-vision',
                      'OCR_PROVIDER_BASE_URL':'https://primary.test/v1', 'OCR_API_KEY_ENV':'TEST_PRIMARY_VISION',
                      'OCR_FALLBACK_PROVIDER':'openai_compatible', 'OCR_FALLBACK_MODEL':'backup-vision',
                      'OCR_FALLBACK_PROVIDER_BASE_URL':'https://backup.test/v1', 'OCR_FALLBACK_API_KEY_ENV':'TEST_BACKUP_VISION'}.items():
        monkeypatch.setattr(b,key,value)
    monkeypatch.setenv('TEST_PRIMARY_VISION','invented')
    monkeypatch.setenv('TEST_BACKUP_VISION','invented')
    assert b.deep_vision_provider().model == 'primary-vision'
    routes = {r['role']:r for r in b.admin_api_routes(101)}
    assert routes['vision_review']['model'] == 'primary-vision'
    assert routes['vision_fallback']['model'] == 'backup-vision'
    assert routes['vision_fallback']['ready']
