import asyncio
import base64
import json
from threading import Event
from io import BytesIO

import pytest
from PIL import Image

from qq_hermes_bridge import media, media_fetch, meme_stickers as memes
from test_action_tools import call
from test_direct_reply_inflight import make_at_event
from test_reply_actions import GROUP
from test_text_sending import scenario
from test_telegram_adapter import runtime as telegram, GROUP as TELEGRAM_GROUP


def image(color=0, fmt='PNG'):
    buf = BytesIO()
    options = {'save_all': True, 'append_images': [Image.new('RGB', (4, 4), 'white')]} if fmt == 'GIF' else {}
    Image.new('RGB', (4, 4), (color, 0, 0)).save(buf, fmt, **options)
    return buf.getvalue()


def admit(store, raw, score=82, safe=True, mid='first', now=1):
    verdict = memes.CuratorVerdict(safe, score, '猫猫叹气', '行吧', '妥协', '接梗')
    return store.admit_evaluated(*memes.validate_sticker_bytes(raw), raw, verdict, 'sender', mid, now)


def test_explicit_stickers_only():
    parts = [{'type': 'image', 'data': {'file': 'ordinary', 'sub_type': 0}},
             {'type': 'image', 'data': {'file': 'a', 'sub_type': 1}},
             {'type': 'image', 'data': {'file': 'b', 'summary': '[动画表情]'}},
             {'type': 'mface', 'data': {'emoji_id': 'c'}}]
    assert [ref.file_id for ref in memes.extract_sticker_refs(parts)] == ['a', 'b', 'c']
    cq = '[CQ:image,file=ordinary,sub_type=0][CQ:mface,emoji_id=c][CQ:image,file=b,summary=&#91;动画表情&#93;]'
    assert [ref.file_id for ref in memes.extract_sticker_refs(cq)] == ['c', 'b']
    assert memes.cooldown_bypass(cq) and memes.cooldown_bypass('来斗图')
    assert not memes.cooldown_bypass(parts[:1]) and not memes.cooldown_bypass('普通问题')


def test_original_animation_and_recall(tmp_path):
    store = memes.MemeStickerStore(tmp_path / '1')
    raw = image(fmt='GIF')
    digest, ext = memes.validate_sticker_bytes(raw)
    assert admit(store, raw) == 'admitted'
    assert store.load_for_send('m01')[0] == raw
    assert store.record_existing_sighting(digest, 'second', 'another', 2) == 'active'
    assert store.revoke_message('first') and store.list_catalog()[0]['seen_count'] == 1
    assert store.revoke_message('another') and not store.list_catalog()
    assert not (store.directory / 'meme_files' / f'{digest}.{ext}').exists()


@pytest.mark.parametrize('score,safe', [(82, False), (20, True)])
def test_veto_never_keeps_media(tmp_path, score, safe):
    store = memes.MemeStickerStore(tmp_path / '1')
    raw = image()
    digest, _ = memes.validate_sticker_bytes(raw)
    assert admit(store, raw, score, safe) == 'vetoed'
    for number in range(5):
        assert store.record_existing_sighting(digest, str(number), str(number), number) == 'vetoed'
    assert not store.list_catalog() and not list((store.directory / 'meme_candidates').iterdir())


def test_frequency_eviction_and_integrity(tmp_path):
    store = memes.MemeStickerStore(tmp_path / '1')
    for number in range(30):
        raw = image(number)
        digest, _ = memes.validate_sticker_bytes(raw)
        admit(store, raw, now=number)
        if number % 2:
            store.record_bot_use(f'm{number+1:02d}', number)
        elif number != 4:
            store.record_existing_sighting(digest, 'another', 'more', number)
    assert admit(store, image(30)) == 'admitted'
    assert len(store.list_catalog()) == 30 and store.load_for_send('m05') is None
    digest, ext = memes.validate_sticker_bytes(image(4))
    assert not (store.directory / 'meme_files' / f'{digest}.{ext}').exists()
    digest, ext = memes.validate_sticker_bytes(image(30))
    (store.directory / 'meme_files' / f'{digest}.{ext}').write_bytes(image(2))
    assert store.load_for_send('m31') is None


def test_candidate_eviction_repeat_cap_and_source_recall(tmp_path, monkeypatch):
    monkeypatch.setattr(memes, 'MAX_CANDIDATES_PER_GROUP', 2)
    store = memes.MemeStickerStore(tmp_path / '1')
    raw = image()
    digest, _ = memes.validate_sticker_bytes(raw)
    assert admit(store, raw, 65) == 'candidate'
    for number in range(10):
        assert store.record_existing_sighting(digest, 'sender', str(number), number) == 'candidate'
    assert store.revoke_message('4') and not store.revoke_message('4')
    admit(store, image(1), 55, now=11)
    admit(store, image(2), 20, now=12)
    assert store.has_known_or_vetoed(digest) == 'none'
    assert len(list((store.directory / 'meme_candidates').iterdir())) == 1
    assert store.revoke_message('first')
    assert not list((store.directory / 'meme_candidates').iterdir())


def test_reject_unsafe_media_and_storage(tmp_path):
    assert memes.validate_sticker_bytes(b'GIF89a') is None
    assert memes.validate_sticker_bytes(b'x' * (memes.MAX_STICKER_BYTES + 1)) is None
    large = BytesIO()
    Image.new('RGB', (2049, 1)).save(large, 'PNG')
    assert memes.validate_sticker_bytes(large.getvalue()) is None
    store = memes.MemeStickerStore(tmp_path / '1')
    store.directory.mkdir(mode=0o700)
    store.path.symlink_to(tmp_path / 'untouched')
    with pytest.raises((ValueError, OSError)):
        admit(store, image())
    assert not (tmp_path / 'untouched').exists()


def test_group_learning_reuses_verdict_and_revokes(monkeypatch, tmp_path):
    from test_conversation_controller_runtime import configure
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'MEME_STICKERS_ENABLED', True)
    monkeypatch.setattr(bridge, 'GROUP_CONFIG_DIR', tmp_path)
    raw, prompts = image(), []
    digest, ext = memes.validate_sticker_bytes(raw)
    async def fetch(ref, *, max_bytes):
        assert max_bytes == memes.MAX_STICKER_BYTES
        return media_fetch.MediaFetchResult(ref, 'ok', raw, 'image/png')
    class Provider:
        def recognize_image(self, prepared, *, prompt):
            prompts.append(prompt)
            data = dict(safe_reusable=True, base_score=65, name='猫猫', meaning='无奈', when_to_use='接梗', ocr_text='')
            return media.MediaRecognition(0, 'image', 'ok', text='```json\n' + json.dumps(data) + '\n```')
    monkeypatch.setattr(bridge, 'fetch_group_image', fetch)
    monkeypatch.setattr(bridge, 'build_ocr_provider', Provider)
    store = bridge.meme_store(GROUP)
    async def send(mid, uid):
        event = make_at_event(message_id=mid, user_id=uid)
        event['message'] = [{'type': 'image', 'data': {'subType': '1', 'file': 'cat'}},
                            {'type': 'text', 'data': {'text': '行吧 https://example.org/private'}}]
        await asyncio.wait_for(bridge.process_onebot_event(event), 3)
        await asyncio.gather(*bridge._meme_inflight_tasks)
    async def run():
        await send(81, 123)
        assert store.has_known_or_vetoed(digest) == 'candidate'
        assert (store.directory / 'meme_candidates' / f'{digest}.{ext}').read_bytes() == raw
        await send(82, 456)
        assert store.list_catalog()[0]['seen_count'] == 2 and len(prompts) == 1
        assert '[发送了待评估表情包]' in prompts[0] and 'example.org' not in prompts[0]
        await bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall', 'group_id': GROUP, 'message_id': 82})
        assert not store.list_catalog() and store.has_known_or_vetoed(digest) == 'candidate'
        assert (store.directory / 'meme_candidates' / f'{digest}.{ext}').read_bytes() == raw
        await bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'group_recall', 'group_id': GROUP, 'message_id': 81})
        assert not store.list_catalog() and store.has_known_or_vetoed(digest) == 'none'
    asyncio.run(asyncio.wait_for(run(), 8))


def test_recall_while_vision_running(monkeypatch, tmp_path):
    from test_conversation_controller_runtime import configure
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'MEME_STICKERS_ENABLED', True)
    monkeypatch.setattr(bridge, 'GROUP_CONFIG_DIR', tmp_path)
    raw, release = image(), Event()
    async def fetch(ref, **kwargs):
        return media_fetch.MediaFetchResult(ref, 'ok', raw, 'image/png')
    monkeypatch.setattr(bridge, 'fetch_group_image', fetch)
    async def run():
        started, loop = asyncio.Event(), asyncio.get_running_loop()
        def evaluate(*args):
            loop.call_soon_threadsafe(started.set)
            assert release.wait(5)
            return memes.CuratorVerdict(True, 85, '猫猫', '', '妥协', '接梗')
        monkeypatch.setattr(memes, 'evaluate_sticker_candidate', evaluate)
        event = make_at_event(message_id=91)
        event['message'] = [{'type': 'mface', 'data': {'file': 'cat'}}]
        await bridge.process_onebot_event(event)
        try:
            await asyncio.wait_for(started.wait(), 3)
            await bridge.process_onebot_event({'post_type': 'notice', 'notice_type': 'message_recall', 'group_id': GROUP, 'message_id': 91})
        finally:
            release.set()
        await asyncio.gather(*bridge._meme_inflight_tasks)
        assert bridge.meme_store(GROUP).has_known_or_vetoed(memes.validate_sticker_bytes(raw)[0]) == 'none'
    asyncio.run(run())


@pytest.mark.parametrize('text', ['', '行吧'])
def test_one_round_meme_and_cooldown(monkeypatch, tmp_path, text):
    raw = image(fmt='GIF')
    cooldown = {}
    def setup(bridge):
        monkeypatch.setattr(bridge, 'MEME_STICKERS_ENABLED', True)
        monkeypatch.setattr(bridge, '_meme_last_sent_at', cooldown)
        monkeypatch.setattr(bridge, 'GROUP_CONFIG_DIR', tmp_path)
        if not cooldown:
            admit(bridge.meme_store(GROUP), raw)
    bridge, result, sent, seen, _, _ = scenario(monkeypatch, [call('send_meme', meme_id='m01', **({'text': text} if text else {}))], setup=setup)
    assert len(seen) == 1 and result['replied'] and len(sent) == 1 + bool(text)
    assert '猫猫叹气' in str(seen[0][0])
    assert sent[-1] == [{'type': 'image', 'data': {'file': 'base64://' + base64.b64encode(raw).decode(), 'sub_type': 1, 'summary': '[动画表情]'}}]
    if text:
        assert sent[0] == [{'type': 'text', 'data': {'text': text}}]
    assert bridge.meme_store(GROUP).list_catalog()[0]['bot_use_count'] == 1 and GROUP in cooldown
    _, _, _, later, _, _ = scenario(monkeypatch, [], setup=setup)
    assert 'send_meme' not in [tool['function']['name'] for tool in later[0][1]]
    assert '猫猫叹气' not in str(later[0][0])


@pytest.mark.parametrize('fmt,method', [('GIF', 'sendAnimation'), ('WEBP', 'sendSticker'), ('PNG', 'sendPhoto')])
def test_telegram_native_outbound(monkeypatch, fmt, method):
    runtime = telegram()
    raw = image(fmt=fmt)
    calls = []
    async def api(name, fields, files):
        calls.append((name, next(iter(files.values()))[1]))
        return {'message_id': 1}
    monkeypatch.setattr(runtime, '_api', api)
    asyncio.run(runtime.send_group_msg(TELEGRAM_GROUP, [{'type': 'image', 'data': {'sub_type': 1, 'file': 'base64://' + base64.b64encode(raw).decode()}}]))
    assert calls == [(method, raw)]


def test_text_guard_and_invalid_target_do_not_send(monkeypatch, tmp_path):
    from test_conversation_controller_runtime import configure
    bridge = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'MEME_STICKERS_ENABLED', True)
    monkeypatch.setattr(bridge, 'GROUP_CONFIG_DIR', tmp_path)
    event = make_at_event()
    targets = bridge.reply_action_targets_for_event(event, '接梗')
    admit(bridge.meme_store(GROUP), image())
    async def check():
        for args, status in [({'text': '拦截'}, 'invalid_text'), ({'reply_to': 'missing'}, 'invalid_target')]:
            result = await bridge.execute_group_action_tool(event, 'send_meme', {'meme_id': 'm01', **args}, targets=targets,
                outputs=bridge.action_tools.Outputs(), epoch=0, accept_meme_text=lambda _: False)
            assert json.loads(result)['status'] == status
        assert bridge.meme_store(GROUP).list_catalog()[0]['bot_use_count'] == 0
    asyncio.run(check())
