"""Invented account quota and draw pipeline tests, without model or QQ calls."""
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import threading

import pytest

from qq_hermes_bridge import draw_command, draw_quota, image_generation
from test_draw_command import configure, png, GROUP


def moment(text):
    return datetime.fromisoformat(text).replace(tzinfo=draw_quota.ZONE)


def test_eight_oclock_period_uses_shanghai_even_from_utc():
    assert draw_quota.period(moment('2026-11-09T07:59:59')) == '2026-11-08'
    assert draw_quota.period(moment('2026-11-09T08:00:00')) == '2026-11-09'
    assert draw_quota.period(datetime(2026, 11, 9, 0, tzinfo=timezone.utc)) == '2026-11-09'


def test_concurrent_reservations_account_isolation_restart_and_refresh(tmp_path):
    clock = [moment('2026-11-09T07:59:59')]
    path = tmp_path / 'quota.json'
    async def run():
        store = draw_quota.Store(path, now=lambda: clock[0])
        jobs = await asyncio.gather(*(store.reserve(111) for _ in range(12)))
        assert sum(r is not None for r in jobs) == 5
        assert await store.used(111) == 0
        other = await store.reserve(222)
        assert other is not None
        store.release(other)
        for number, job in enumerate(jobs[:5], 1):
            assert await store.complete(job) == number
            assert await store.complete(job) == number  # Same result is never charged twice.
        assert await store.reserve(111) is None
        restarted = draw_quota.Store(path, now=lambda: clock[0])
        assert await restarted.used(111) == 5 and await restarted.used(222) == 0
        assert await restarted.reserve(111) is None
        clock[0] = moment('2026-11-09T08:00:00')
        assert await restarted.used(111) == 0
        fresh = await restarted.reserve(111)
        assert await restarted.complete(fresh) == 1
        assert not restarted.pending
    asyncio.run(run())
    text = path.read_text()
    assert '111' not in text and '222' not in text and path.stat().st_mode & 0o777 == 0o600


def test_release_and_cross_reset_completion_charge_admission_period(tmp_path):
    clock = [moment('2026-11-09T07:59:59')]
    async def run():
        store = draw_quota.Store(tmp_path / 'quota.json', now=lambda: clock[0])
        failed = await store.reserve(111)
        store.release(failed)
        assert await store.used(111) == 0
        old = await store.reserve(111)
        clock[0] = moment('2026-11-09T08:00:00')
        new = await store.reserve(111)
        assert await store.complete(old) == 1 and await store.used(111) == 0
        assert await store.complete(new) == 1 and await store.used(111) == 1
    asyncio.run(run())


@pytest.mark.parametrize('body', ['garbage', '[]', '{"version":2,"days":{}}',
    '{"version":1,"days":{"2026-11-09":{"bad":20}}}'])
def test_corrupt_storage_never_resets_quota(tmp_path, body):
    path = tmp_path / 'quota.json'
    path.write_text(body)
    async def run():
        store = draw_quota.Store(path)
        with pytest.raises(draw_quota.Unavailable): await store.reserve(111)
    asyncio.run(run())
    assert path.read_text() == body


def test_write_failure_blocks_new_generation_but_keeps_success_charge(monkeypatch):
    store = draw_quota.Store(None)
    def fail(*args): raise OSError('synthetic')
    monkeypatch.setattr(store, '_save', fail)
    async def run():
        job = await store.reserve(111)
        with pytest.raises(draw_quota.Unavailable): await store.complete(job)
        assert job.used == 1 and not store.pending
        with pytest.raises(draw_quota.Unavailable): await store.reserve(111)
    asyncio.run(run())


def test_cancellation_during_commit_waits_for_durable_write(tmp_path, monkeypatch):
    store = draw_quota.Store(tmp_path / 'quota.json')
    entered, release = threading.Event(), threading.Event()
    original = store._save
    def slow(days):
        entered.set()
        assert release.wait(3)
        original(days)
    monkeypatch.setattr(store, '_save', slow)
    async def run():
        job = await store.reserve(111)
        task = asyncio.create_task(store.complete(job))
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            task.cancel()
            await asyncio.sleep(.01)
            assert not task.done() and store.lock.locked()
        finally:
            release.set()
        with pytest.raises(asyncio.CancelledError): await task
        assert job.used == 1 and not store.pending
        assert await draw_quota.Store(store.path).used(111) == 1
    asyncio.run(run())


def setup(monkeypatch, tmp_path):
    bridge, event = configure(monkeypatch)
    monkeypatch.setattr(bridge, 'DRAW_QUOTA', draw_quota.Store(tmp_path / 'quota.json'))
    sent, calls = [], []
    async def prepare(job, content):
        calls.append('prepare')
        return 'invented cat'
    async def generate(prompt):
        calls.append('generate')
        return png()
    async def send(group, message):
        sent.append((group, message))
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(bridge, 'prepare_draw_prompt', prepare)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    return bridge, event, sent, calls


def test_success_five_images_tool_and_command_share_account_across_groups(monkeypatch, tmp_path):
    bridge, event, sent, calls = setup(monkeypatch, tmp_path)
    async def run():
        for i in range(5):
            request = {**event, 'group_id': GROUP + i % 2, 'message_id': 100 + i}
            if i % 2:
                assert json.loads(bridge.submit_draw_tool(request, {'description': 'cat'}, epoch=0))['status'] == 'accepted'
            else:
                assert (await bridge.submit_draw_command(request))['status'] == 'accepted'
            await bridge.DRAW_FLIGHT.for_group(request['group_id']).task
            group, message = sent[-1]
            assert group == request['group_id'] and message[0] == {'type': 'at', 'data': {'qq': str(event['user_id'])}}
            assert message[1]['type'] == 'image' and message[2]['data']['text'] == f' ({i+1}/5)'
        assert calls.count('generate') == 5
        before = len(sent)
        assert json.loads(bridge.submit_draw_tool({**event, 'message_id': 999}, {'description': 'cat'}, epoch=0))['status'] == 'accepted'
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert len(sent) == before + 1 and '已用尽' in sent[-1][1][-1]['data']['text']
        assert calls.count('prepare') == 5 and calls.count('generate') == 5
        assert await bridge.DRAW_QUOTA.used(event['user_id']) == 5
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


@pytest.mark.parametrize('failure', ['prepare', 'generate', 'recalled', 'recalled_after_generation', 'cancelled'])
def test_failed_or_cancelled_request_releases_reservation(monkeypatch, tmp_path, failure):
    bridge, event, sent, calls = setup(monkeypatch, tmp_path)
    started = asyncio.Event()
    async def prepare(job, content):
        if failure == 'prepare': raise TimeoutError()
        if failure == 'recalled': bridge.DRAW_FLIGHT.invalidate(GROUP)
        return 'cat'
    async def generate(prompt):
        started.set()
        if failure == 'cancelled': await asyncio.Event().wait()
        if failure == 'recalled_after_generation':
            bridge.DRAW_FLIGHT.invalidate(GROUP)
            return png()
        raise image_generation.GenerationError('timeout')
    monkeypatch.setattr(bridge, 'prepare_draw_prompt', prepare)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    async def run():
        await bridge.submit_draw_command(event)
        task = bridge.DRAW_FLIGHT.for_group(GROUP).task
        if failure == 'cancelled':
            await started.wait()
            await bridge.DRAW_FLIGHT.close()
        await asyncio.gather(task, return_exceptions=True)
        assert await bridge.DRAW_QUOTA.used(event['user_id']) == 0 and not bridge.DRAW_QUOTA.pending
        if failure == 'recalled_after_generation':
            assert started.is_set()
            assert not any(segment['type'] == 'image' for _, message in sent for segment in message)
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


def test_send_failure_and_resend_charge_once_even_at_limit(monkeypatch, tmp_path):
    bridge, event, sent, calls = setup(monkeypatch, tmp_path)
    fail = [True]
    async def send(group, message):
        sent.append((group, message))
        if any(s['type'] == 'image' for s in message) and fail[0]:
            return {'status': 'failed', 'retcode': 100}
        return {'status': 'ok', 'data': {'message_id': 900 + len(sent)}}
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        for _ in range(4):
            await bridge.DRAW_QUOTA.complete(await bridge.DRAW_QUOTA.reserve(event['user_id']))
        await bridge.submit_draw_command(event)
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert await bridge.DRAW_QUOTA.used(event['user_id']) == 5
        fail[0] = False
        retry = {**event, 'message_id': 999, 'message': [{'type': 'text', 'data': {'text': '/draw 重发'}}]}
        await bridge.submit_draw_command(retry)
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert calls.count('generate') == 1 and await bridge.DRAW_QUOTA.used(event['user_id']) == 5
        assert sent[-1][1][-1]['data']['text'] == ' (5/5)'
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


def test_last_credit_cannot_be_spent_twice_in_different_groups(monkeypatch, tmp_path):
    bridge, event, sent, calls = setup(monkeypatch, tmp_path)
    started, finish = asyncio.Event(), asyncio.Event()
    async def generate(prompt):
        calls.append('generate')
        started.set()
        await finish.wait()
        return png()
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    async def run():
        for _ in range(4):
            await bridge.DRAW_QUOTA.complete(await bridge.DRAW_QUOTA.reserve(event['user_id']))
        await bridge.submit_draw_command(event)
        first = bridge.DRAW_FLIGHT.for_group(GROUP).task
        await started.wait()
        await bridge.submit_draw_command({**event, 'group_id': GROUP + 1})
        await bridge.DRAW_FLIGHT.for_group(GROUP + 1).task
        assert calls.count('generate') == 1
        assert '进行中的任务占用' in sent[-1][1][-1]['data']['text']
        finish.set()
        await first
        assert await bridge.DRAW_QUOTA.used(event['user_id']) == 5
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


def test_store_error_does_not_discard_generated_image_or_allow_more_work(monkeypatch, tmp_path):
    bridge, event, sent, calls = setup(monkeypatch, tmp_path)
    def fail(*args): raise OSError('synthetic')
    monkeypatch.setattr(bridge.DRAW_QUOTA, '_save', fail)
    async def run():
        await bridge.submit_draw_command(event)
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert sent[-1][1][1]['type'] == 'image' and sent[-1][1][-1]['data']['text'] == ' (1/5)'
        await bridge.submit_draw_command({**event, 'message_id': 999})
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert '次数暂时读取失败' in sent[-1][1][-1]['data']['text']
        assert calls.count('generate') == 1
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


@pytest.mark.parametrize('previous_count', [4, 5, 7, 10])
def test_lower_limit_preserves_existing_usage_and_refresh(tmp_path, previous_count):
    clock = [moment('2026-11-09T19:00:00')]
    path = tmp_path / 'quota.json'
    key = draw_quota.Store.account(111)
    path.write_text(json.dumps({'version': 1, 'days': {'2026-11-09': {key: previous_count}}}))
    async def run():
        store = draw_quota.Store(path, now=lambda: clock[0])
        assert await store.used(111) == previous_count
        reservation = await store.reserve(111)
        assert (reservation is not None) == (previous_count < 5)
        if reservation is not None:
            assert await store.complete(reservation) == 5
        # A historical over-limit account must not invalidate everyone else's ledger.
        assert await store.complete(await store.reserve(222)) == 1
        restarted = draw_quota.Store(path, now=lambda: clock[0])
        assert await restarted.used(111) == max(5, previous_count)
        assert await restarted.reserve(111) is None
        clock[0] = moment('2026-11-10T08:00:00')
        assert await restarted.used(111) == 0
        reservations = [await restarted.reserve(111) for _ in range(6)]
        assert sum(r is not None for r in reservations) == 5
    asyncio.run(run())


@pytest.mark.parametrize('count', [-1, True, 1.5, '5'])
def test_count_validation_still_rejects_invalid_values(tmp_path, count):
    path = tmp_path / 'quota.json'
    path.write_text(json.dumps({'version': 1, 'days': {
        '2026-11-09': {draw_quota.Store.account(111): count}}}))
    async def run():
        store = draw_quota.Store(path)
        with pytest.raises(draw_quota.Unavailable):
            await store.used(111)
    asyncio.run(run())
