"""Invented group concurrency and main-model image tool integration; no QQ/API calls."""
import asyncio
import json

import pytest

from qq_hermes_bridge import answer_agent, answer_tools, draw_command, image_generation
from test_draw_command import configure, GROUP
from test_answer_agent import turn
from test_direct_reply_inflight import make_at_event


def test_groups_run_concurrently_and_recall_retention_are_isolated():
    async def run():
        pool = draw_command.GroupFlights()
        finish = asyncio.Event()
        started = []
        async def process(job):
            started.append(job.group_id)
            await finish.wait()
        async def failed(*args):
            pytest.fail('unexpected failure')
        first = {'group_id': 1, 'user_id': 3, 'message_id': 11}
        second = {**first, 'group_id': 2}
        assert pool.submit(first, 0, process, failed) == 'accepted'
        assert pool.submit(second, 0, process, failed) == 'accepted'
        assert pool.submit({**first, 'message_id': 12, 'user_id': 4}, 0, process, failed) == 'queued'
        assert pool.in_progress(1, 4, 0) and pool.status()['waiting'] == 1
        a, b = pool.for_group(1), pool.for_group(2)
        assert a.context_work is not b.context_work
        jobs = [a.task, b.task]
        await asyncio.sleep(.01)
        assert set(started) == {1, 2}
        a.retain(a.active, b'first')
        b.active.image_prompt = 'second prompt'
        b.retain(b.active, b'second')
        assert pool.status()['active_groups'] == 2 and pool.status()['retained_groups'] == 2
        pool.invalidate(1)
        assert not pool.in_progress(1, 4, 0) and pool.status()['waiting'] == 0
        assert a.active.cancelled and a.retained is None
        assert not b.active.cancelled
        retry = draw_command.Request(second, 2, 0)
        assert b.retained_image(retry) == b'second' and retry.image_prompt == 'second prompt'
        finish.set()
        await asyncio.gather(*jobs)
        assert len(started) == 2
        assert not pool.status()['busy']
        assert pool.submit({**first, 'message_id': 12}, 0, process, failed) == 'duplicate'
        await pool.close()
        assert not pool.status()['retained_result']
        assert pool.submit(first, 0, process, failed) == 'unavailable'
    asyncio.run(run())


def test_tool_and_command_share_group_slot_and_per_message_dedup(monkeypatch):
    bridge, event = configure(monkeypatch)
    started, release = [], asyncio.Event()
    async def process(job):
        started.append(job)
        await release.wait()
    monkeypatch.setattr(bridge, 'process_draw_request', process)
    async def run():
        args = {'description': '画一只蓝色小猫'}
        result = json.loads(bridge.submit_draw_tool(event, args, epoch=0))
        assert result['status'] == 'accepted'
        assert json.loads(bridge.submit_draw_tool(event, args, epoch=0))['status'] == 'duplicate'
        second = {**event, 'message_id': 702}
        assert json.loads(bridge.submit_draw_tool(second, args, epoch=0))['status'] == 'queued'
        other = {**event, 'group_id': GROUP+1}
        assert json.loads(bridge.submit_draw_tool(other, args, epoch=0))['status'] == 'accepted'
        assert json.loads(bridge.submit_draw_tool(other, {**args, 'group_id': GROUP}, epoch=0))['status'] == 'invalid_arguments'
        jobs = [bridge.DRAW_FLIGHT.for_group(g).task for g in (GROUP, GROUP+1)]
        await asyncio.sleep(.01)
        assert len(started) == 2 and all(j.description == args['description'] for j in started)
        # The source event and its original identity/quote are retained, not rewritten as /draw.
        assert started[0].event == event
        await bridge.submit_draw_command({**event, 'message_id': 703})
        assert len(started) == 2
        release.set()
        await asyncio.gather(*jobs)
        assert json.loads(bridge.submit_draw_tool(event, args, epoch=0))['status'] == 'duplicate'
        await bridge.DRAW_FLIGHT.close()
    async def notice(*args, **kwargs): return {'ok': True}
    monkeypatch.setattr(bridge, 'draw_notice', notice)
    asyncio.run(run())


@pytest.mark.parametrize('mode', ['disabled', 'private', 'recalled'])
def test_tool_rechecks_source_and_switch_without_starting_work(monkeypatch, mode):
    bridge, event = configure(monkeypatch)
    if mode == 'disabled': monkeypatch.setattr(bridge, 'DRAW_ENABLED', False)
    if mode == 'private': event['message_type'] = 'private'
    if mode == 'recalled': bridge._reply_trace_epochs[GROUP] = 1
    result = json.loads(bridge.submit_draw_tool(event, {'description': ''}, epoch=0))
    assert result['status'] == 'unavailable' and not bridge.DRAW_FLIGHT.groups


def test_actual_main_model_calls_draw_without_waiting_for_image(monkeypatch):
    bridge, _ = configure(monkeypatch)
    event = make_at_event(message_id=801, text='帮我画个蓝色小猫')
    release, started = asyncio.Event(), asyncio.Event()
    jobs, schemas = [], []
    async def process(job):
        jobs.append(job)
        started.set()
        await release.wait()
    monkeypatch.setattr(bridge, 'process_draw_request', process)
    replies = iter([turn(calls=[('draw', {'description': '蓝色小猫，柔光'})]), turn('好，正在画。')])
    async def complete(session, *args, **kwargs):
        schemas.append({s['function']['name'] for s in args[0]})
        return next(replies)
    monkeypatch.setattr(bridge.native_chat, 'complete', complete)
    async def run():
        result, _ = await bridge.generate_direct_agent_reply('虚构请求', GROUP, event, {}, '帮我画个蓝色小猫')
        assert result['ok'] and result['reply'] == '好，正在画。'
        assert 'draw' in schemas[0]
        await started.wait()
        assert len(jobs) == 1 and jobs[0].description == '蓝色小猫，柔光'
        task = bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert not task.done()
        release.set()
        await task
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


def test_draw_is_opt_in_and_never_a_subagent_read_tool():
    from qq_hermes_bridge import subagent, turn_understanding
    assert 'draw' not in subagent.READ_TOOLS | turn_understanding.READ_TOOLS
    assert not answer_tools.enabled_tools(web=False, memory=False, images=False)
    assert answer_tools.enabled_tools(web=False, memory=False, images=False, draw=True) == [answer_agent.DRAW_TOOL]


@pytest.mark.parametrize('required,early', [(False, False), (False, True), (True, True)])
def test_controller_drawing_respects_participation_and_preserves_plan(required, early):
    from qq_hermes_bridge import conversation_controller
    from test_reply_actions import targets
    from test_conversation_controller import submit, SKIP
    state = conversation_controller.Controller(targets())
    drawing = turn(calls=[('draw', {'description': '蓝色小猫'})])
    blocked = early and not required
    replies = iter([drawing, SKIP] if blocked else
                   [drawing, submit(), turn('正在画。')] if early else
                   [submit(), drawing, turn('正在画。')])
    executed, seen = [], []
    async def complete(messages, tools, *args):
        seen.append({s['function']['name'] for s in tools})
        return next(replies)
    async def execute(name, args, timeout):
        executed.append(name)
        return '{"status":"accepted"}'
    result = asyncio.run(answer_agent.run([], tools=[answer_agent.DRAW_TOOL],
        complete=complete, execute=execute, accept=bool, repair=lambda _: 'retry',
        controller=state, targets=state.targets, participation_required=True, reply_required=required))
    if blocked:
        assert not executed and result.delivery.action == 'silence'
        assert 'draw' not in seen[0]
    else:
        assert executed == ['draw'] and result.text == '正在画。'
        assert state.plan is not None and state.reading_returns == 0


@pytest.mark.parametrize('description', ['', '重发', '蓝色小猫，柔光'])
def test_tool_uses_original_requester_and_normal_delivery_pipeline(monkeypatch, description):
    from test_draw_command import png
    bridge, _ = configure(monkeypatch)
    event = make_at_event(message_id=901, text='帮我画张图')
    calls, sent = [], []
    async def prepare(job, content):
        assert job.event == event
        calls.append(content)
        return 'prepared visual prompt'
    async def generate(prompt):
        assert prompt == 'prepared visual prompt'
        return png()
    async def send(group, message):
        assert group == GROUP
        sent.append(message)
        return {'status': 'ok', 'data': {'message_id': 902}}
    monkeypatch.setattr(bridge, 'prepare_draw_prompt', prepare)
    monkeypatch.setattr(bridge.DRAW_CLIENT, 'generate', generate)
    monkeypatch.setattr(bridge, 'send_group_msg', send)
    async def run():
        assert json.loads(bridge.submit_draw_tool(event, {'description': description}, epoch=0))['status'] == 'accepted'
        await bridge.DRAW_FLIGHT.for_group(GROUP).task
        assert calls == [description]
        assert sent[0][-1]['data']['text'] == '任务收到，生成中。'
        assert sent[1][0] == {'type': 'at', 'data': {'qq': str(event['user_id'])}}
        assert sent[1][1]['type'] == 'image'
        assert 'prepared visual prompt' in bridge.recent_messages_for_group(GROUP)[-1]['text']
        await bridge.DRAW_FLIGHT.close()
    asyncio.run(run())


@pytest.mark.parametrize('payload,stage', [({}, 'response_shape'),
    ({'data': [{'url': 'http://private.invalid/image'}]}, 'image_field'),
    ({'data': [{'b64_json': '!!!'}]}, 'base64_decode'),
    ({'data': [{'b64_json': 'bm90IGFuIGltYWdl'}]}, 'pixel_decode')])
def test_invalid_image_diagnostics_are_content_free(payload, stage):
    with pytest.raises(image_generation.GenerationError) as caught:
        image_generation.decode_image(payload)
    assert str(caught.value) == 'invalid_image' and caught.value.stage == stage
    assert 'private.invalid' not in str(caught.value)


def test_invalid_image_is_not_misreported_as_invalid_json(monkeypatch):
    import httpx
    from qq_hermes_bridge import model_usage
    monkeypatch.setenv('DRAW_TEST_KEY', 'invented')
    observations = []
    def record(payload, **kwargs):
        observations.append((kwargs['outcome'], kwargs['response_classifier'](payload)))
    monkeypatch.setattr(model_usage, 'record', record)
    route = image_generation.Route('https://provider.test', 'DRAW_TEST_KEY', 'image')
    client = image_generation.Client(route, route, transport=httpx.MockTransport(
        lambda req: httpx.Response(200, json={'data': [{'b64_json': '!!!'}]})))
    with pytest.raises(image_generation.GenerationError):
        asyncio.run(client.generate('invented scene'))
    assert observations == [('ok', 'invalid')]


def test_missing_resend_allows_same_message_to_request_new_generation():
    async def check():
        pool = draw_command.GroupFlights()
        event = {'group_id': 1, 'user_id': 7, 'message_id': 14}
        jobs = []

        async def run(job):
            jobs.append(job)

        assert pool.submit(event, 3, run, None, resend=True) == 'no_image'
        assert not pool.status()['busy']
        assert pool.submit(event, 3, run, None, description='猫') == 'accepted'
        assert pool.in_progress(1, 7, 3)
        assert not any([pool.in_progress(1, 8, 3), pool.in_progress(2, 7, 3), pool.in_progress(1, 7, 4)])
        await pool.groups[1].task
        assert not pool.in_progress(1, 7, 3)
        assert len(jobs) == 1 and not jobs[0].resend

    asyncio.run(check())
