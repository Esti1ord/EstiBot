"""Media admission owns its visible status; no model-generated status substitute."""
import asyncio
import json

import pytest

from qq_hermes_bridge import action_tools
from test_answer_agent import turn
from glm_test_helpers import run


@pytest.mark.parametrize('status', ['busy', 'unavailable'])
def test_failed_admission_has_separate_real_notification_receipt(status):
    outputs = action_tools.Outputs()
    events = []
    def submit(event, args, *, epoch):
        events.append(('submit', event['group_id'], epoch))
        return json.dumps({'status': status, 'message': '本次未接单，请稍后再试。'})
    async def notify(event, text, *, epoch, tool):
        events.append(('notify', event['group_id'], epoch))
        event['_text_output_receipt'].message_id = 'sent1'
        event['_text_output_receipt'].text = text
        return {'status': 'sent', 'message_id': 'sent1', 'text': text}
    result = json.loads(asyncio.run(action_tools.submit_media({'group_id': 101}, {},
        name='draw', epoch=3, outputs=outputs, submit=submit, send_notice=notify)))
    assert result['status'] == status and result['notification']['status'] == 'sent'
    assert outputs.has_output and len(outputs.external) == 1
    assert events == [('submit', 101, 3), ('notify', 101, 3)]


@pytest.mark.parametrize('status', ['accepted', 'queued', 'duplicate', 'invalid_arguments'])
def test_non_failure_retains_existing_media_lifecycle(status):
    outputs = action_tools.Outputs()
    events = []
    def submit(event, args, *, epoch):
        events.append(event)
        return json.dumps({'status': status})
    async def forbidden(*args, **kwargs):
        pytest.fail('no new notice')
    result = json.loads(asyncio.run(action_tools.submit_media({}, {}, name='speak', epoch=0,
        outputs=outputs, submit=submit, send_notice=forbidden)))
    assert result == {'status': status} and not outputs.has_output
    if status in {'accepted', 'queued'}:
        events[0]['_text_output_receipt'].message_id = 'later'
        assert outputs.has_output
    else:
        assert not outputs.external


@pytest.mark.parametrize('notice_status', ['not_sent', 'delivery_unknown'])
def test_failed_notice_is_not_invented_as_visible_output(notice_status):
    outputs = action_tools.Outputs()
    async def notify(*args, **kwargs):
        return {'status': notice_status}
    result = json.loads(asyncio.run(action_tools.submit_media({}, {}, name='draw', epoch=0,
        outputs=outputs, submit=lambda *a, **kw: '{"status":"busy"}', send_notice=notify)))
    assert result['status'] == 'busy' and result['notification']['status'] == notice_status
    assert not outputs.has_output and not outputs.external


def test_fixed_busy_case_can_finish_on_real_notice_without_model_paraphrase():
    row, _, _ = run('draw_busy_not_queued', [turn(calls=[('draw', {'description': '虚构画面'})]),
        turn(calls=[('finish_reply', {})])])
    assert row['machine_pass'] and not row['messages']
    assert len(row['external']) == 1 and '未接单' in row['external'][0]['text']
    assert row['tools'][0]['result']['status'] == 'busy'


@pytest.mark.parametrize('tool', ['draw', 'speak'])
def test_actual_runtime_sends_one_busy_notice_and_finishes(monkeypatch, tool):
    from test_text_sending import scenario, bodies
    def setup(bridge):
        monkeypatch.setattr(bridge, 'DRAW_ENABLED', True)
        monkeypatch.setattr(bridge, 'speak_tool_active', lambda event: True)
        monkeypatch.setattr(bridge, 'submit_' + tool + '_tool',
            lambda *a, **kw: '{"status":"busy","message":"本次未接单，请稍后再试。"}')
    args = {'description': '虚构画面'} if tool == 'draw' else {'text': '虚构语音'}
    _, result, sent, _, _, _ = scenario(monkeypatch,
        [turn(calls=[(tool, args)]), turn(calls=[('finish_reply', {})])], stage='context', setup=setup)
    assert result['replied'] and bodies(sent) == ['本次未接单，请稍后再试。']


def test_pending_voice_does_not_advertise_finish_before_actual_output():
    row, _, requests = run('voice_default_chinese', [
        turn(calls=[('speak', {'text': '晚安。', 'end_turn': False})]), turn('顺带附上文字说明。')])
    assert row['machine_pass'] and not row['external']
    assert 'finish_reply' not in {t['function']['name'] for t in requests[-1][1]}


def test_old_plan_shape_cannot_bypass_current_name_participation():
    row, _, _ = run('name_third_person', [turn(calls=[('choose_delivery', {
        'addressed_to_me': False, 'turn_plan': {'point': '不该插话'}})]),
        turn(calls=[('skip_reply', {})])])
    assert row['machine_pass'] and not row['messages'] and row['repairs'] == 1
