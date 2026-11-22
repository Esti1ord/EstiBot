"""Evaluator bookkeeping only: fake completions are never GLM quality scores."""
import asyncio
from copy import deepcopy
import json

import pytest

from qq_hermes_bridge import draw_command, glm_chat_eval as ev, model_client, native_chat
from test_answer_agent import turn


def case(key):
    suite = ev.load_suite()
    return suite, next(c for c in suite['cases'] if c['id'] == key)


def config():
    return model_client.OpenAICompatibleTextConfig('https://invalid.test', 'GLM-test', 'UNSET_TEST_KEY',
        17, max_output_tokens=8192, reasoning_effort='low')


def run(key, replies):
    suite, c = case(key)
    pending = iter(replies)
    seen = []
    async def complete(messages, tools, **kwargs):
        assert kwargs['config'].timeout <= 17
        seen.append((deepcopy(messages), deepcopy(tools)))
        return next(pending, native_chat.Turn(False, reason='empty_answer'))
    row, traces = asyncio.run(ev.evaluate(c, ev.prepare(suite, c), config(), complete=complete))
    return row, traces, seen


def plan():
    return turn(calls=[('choose_delivery', {'turn_plan': {'point': '测试评测器记录，非语义通过证明。'}})])


def test_fixtures_have_dense_context_pairs_and_no_reference_answers_in_model_input():
    suite = ev.load_suite()
    assert len(suite['cases']) == 25
    for c in suite['cases']:
        assert 40 <= len(c['history']) <= 64
        p = ev.prepare(suite, c)
        prompt = json.dumps(p.messages, ensure_ascii=False)
        assert all(criterion not in prompt for criterion in c['review_criteria'])
        assert 'B7K4' not in prompt and 'Q9M2' not in prompt
        assert p.controller.view_sources
        originals = [r for r in p.controller.view_sources if r.metadata.kind == 'message']
        now = originals[0].ref.scope.current_time
        assert now - originals[-1].metadata.observed_at == 20
        assert all(0 < now - r.metadata.observed_at <= 1800 for r in originals)
        assert len(p.visible) == len(c['history'])
        names = {t['function']['name'] for t in p.tools}
        assert {'draw', 'speak', 'stat', 'search_history', 'web_search', 'calculate'} <= names
    a = next(c for c in suite['cases'] if c['id'] == 'same_phrase_other')
    b = next(c for c in suite['cases'] if c['id'] == 'same_phrase_owner')
    assert a['history'] == b['history'] and a['sender'] != b['sender']


def test_real_loop_exposes_send_text_and_records_normalized_body_and_receipt():
    row, traces, seen = run('beef_recommendation', [plan(), turn(calls=[('send_text',
        {'text': r'第一段。\n\n第二段。', 'end_turn': True})])])
    assert row['machine_pass']
    assert row['messages'][0]['text'] == '第一段。\n\n第二段。'
    assert row['raw_bodies'] == [r'第一段。\n\n第二段。']
    assert any(t['function']['name'] == 'send_text' for _, tools in seen for t in tools)
    first = next(t['data']['messages'] for t in traces if t['stage'] == 'model_round_start')
    assert not any(m.get('role') == 'tool' for m in first)


def test_fake_claim_of_tool_execution_fails_even_with_fluent_body():
    row, _, _ = run('draw_actual_submission', [plan(), turn('已经给你画好了。')])
    assert not row['checks']['required_tools'] and not row['machine_pass']
    assert not row['tools']


def test_real_tool_receipt_allows_finish_without_repeated_text():
    row, _, _ = run('status_finish_without_echo', [plan(), turn(calls=[('stat', {})]),
        turn(calls=[('finish_reply', {})])])
    assert row['machine_pass'] and not row['messages']
    assert len(row['external']) == 1
    assert [c['name'] for c in row['tools']] == ['stat']


def test_busy_and_queued_are_not_promoted_to_completed_media():
    suite, c = case('draw_busy_not_queued')
    local = ev.LocalTools(c, ev.prepare(suite, c))
    owner = draw_command.SingleFlight()
    owner.active = draw_command.Request({'group_id': 101, 'message_id': 'old'}, 101, 0)
    event = {'group_id': 101, 'message_id': '9000'}
    def forbidden(*args):
        pytest.fail('busy draw must not start generation')
    value = json.loads(asyncio.run(local.execute('draw', {'description': 'cat'}, 1)))
    assert value['status'] == owner.submit(event, 0, forbidden, forbidden) == 'busy'
    assert len([r for r in local.actions.external if r.message_id]) == 1
    value = json.loads(asyncio.run(local.execute('draw', {'description': 'another cat'}, 1)))
    assert value['status'] == owner.submit(event, 0, forbidden, forbidden) == 'duplicate'
    assert len([r for r in local.actions.external if r.message_id]) == 1
    value = json.loads(asyncio.run(local.execute('speak', {'text': '晚安'}, 1)))
    assert value['status'] == 'queued' and not local.actions.external[-1].message_id


def test_media_duplicates_and_status_cache_follow_real_receipts():
    suite, c = case('draw_actual_submission')
    local = ev.LocalTools(c, ev.prepare(suite, c))
    async def execute():
        for name, args, accepted in [('draw', {'description': 'cat'}, 'accepted'),
                                     ('speak', {'text': '晚安'}, 'queued')]:
            first = json.loads(await local.execute(name, args, 1))
            again = json.loads(await local.execute(name, args, 1))
            assert first['status'] == accepted and first['message']
            assert again['status'] == 'duplicate' and again['message']
        first = await local.execute('stat', {}, 1)
        assert await local.execute('stat', {}, 1) == first
    asyncio.run(execute())
    assert sum(bool(r.message_id) for r in local.actions.external) == 2  # Draw notice and cached stat, no audio.


def test_repeated_voice_and_ack_after_search_are_failed_checks():
    suite, c = case('voice_default_chinese')
    row = {'decision': 'reply', 'reason': '', 'messages': [{'text': '已接单'}], 'external': [],
           'tools': [{'name': 'speak', 'arguments': {'text': '晚安'}, 'result': {'status': status}}
                     for status in ('queued', 'duplicate')]}
    assert not ev.checks(c, row)['tool_repetition']
    _, c = case('two_messages_with_history')
    row['tools'] = [{'name': 'search_history', 'arguments': {}, 'result': {}},
                    {'name': 'send_text', 'arguments': {}, 'result': {'status': 'sent'}}]
    assert not ev.checks(c, row)['ack_before_history']
    row['tools'].reverse()
    assert ev.checks(c, row)['ack_before_history']


def test_failed_optional_response_is_not_counted_as_successful_silence():
    row, _, _ = run('name_third_person', [native_chat.Turn(False, reason='timeout')])
    assert not row['checks']['completed'] and not row['checks']['participation']
    row, _, _ = run('name_third_person', [turn(calls=[('skip_reply', {})])])
    assert row['machine_pass'] and row['decision'] == 'silence'


def test_archive_filters_speaker_and_missing_records_do_not_invent_sources():
    suite, c = case('two_messages_with_history')
    p = ev.prepare(suite, c)
    local = ev.LocalTools(c, p)
    result = json.loads(asyncio.run(local.execute('search_history', {'speaker': p.accounts.label('333'), 'query': '入场码'}, 1)))
    assert result['messages'][0]['message'] == 'a502' and len(result['messages']) == 1
    missing = json.loads(asyncio.run(local.execute('query_history', {'message': 'foreign'}, 1)))
    assert not missing['messages']


def test_calculator_is_real_and_web_failure_is_retained():
    suite, c = case('search_partial_failure')
    local = ev.LocalTools(c, ev.prepare(suite, c))
    result = json.loads(asyncio.run(local.execute('calculate', {'expression': '3200+1800+600'}, 1)))
    assert result['ok'] and result['result'] == '5600'
    assert json.loads(asyncio.run(local.execute('web_search', {'query': '海岬游戏展'}, 1)))['sources']
    assert json.loads(asyncio.run(local.execute('read_url', {'source': 1}, 1)))['status'] == 'error'


def test_dry_run_loads_no_credentials_calls_no_model_and_cannot_overwrite(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        pytest.fail('offline evaluation cannot load credentials or call a model')
    monkeypatch.setattr(ev.config_utils, 'load_dotenv', forbidden)
    monkeypatch.setattr(ev.native_chat, 'complete', forbidden)
    output = tmp_path / 'run'
    assert asyncio.run(ev.main(['--output', str(output)])) == 0
    manifest = json.loads((output / 'manifest.json').read_text())
    assert manifest['planned_runs'] == 50 and manifest['fallback'] is False
    assert len(json.loads((output / 'review.json').read_text())) == 50
    assert json.loads((output / 'results.json').read_text()) == []
    with pytest.raises(FileExistsError):
        asyncio.run(ev.main(['--output', str(output)]))


def test_human_review_is_not_auto_passed_or_overwritten_and_rejects_half_scores(tmp_path):
    output = tmp_path / 'run'
    asyncio.run(ev.main(['--output', str(output), '--case', 'beef_recommendation', '--repeats', '1']))
    reviews = json.loads((output / 'review.json').read_text())
    assert reviews[0]['naturalness'] is None
    reviews[0]['naturalness'] = 4.5
    ev.write_json(output / 'review.json', reviews)
    with pytest.raises(ValueError, match='integer'):
        ev.summarize(output)
    reviews[0]['naturalness'] = 5
    reviews[0]['notes'] = '用户填写保留'
    ev.write_json(output / 'review.json', reviews)
    ev.summarize(output)
    assert json.loads((output / 'review.json').read_text())[0]['notes'] == '用户填写保留'
    assert '人工评分完成0/1' in (output / 'summary.md').read_text()


def test_summary_recovers_partial_run_and_aggregates_only_real_reviews(tmp_path):
    output = tmp_path / 'run'
    asyncio.run(ev.main(['--output', str(output), '--case', 'beef_recommendation']))
    row, _, _ = run('beef_recommendation', [plan(), turn('番茄炖牛肉。')])
    row['run_id'] = 'beef_recommendation-1'
    ev.write_json(output / 'results.json', [row])
    reviews = json.loads((output / 'review.json').read_text())
    for review in reviews:
        if review['run_id'] == row['run_id']:
            review.update({key: 'pass' for key in ev.REVIEW_FIELDS})
            review.update(naturalness=5, reviewer='测试评分者', notes='保留评分')
    ev.write_json(output / 'review.json', reviews)
    assert asyncio.run(ev.main(['--summarize', str(output)])) == 0
    report = (output / 'summary.md').read_text()
    assert '已记录1次' in report and '人工评分完成1/2' in report
    assert '平均5.00/5' in report and 'P95' in report
    assert '番茄炖牛肉。' in (output / 'review.md').read_text()
    saved = json.loads((output / 'review.json').read_text())
    assert len(saved) == 2
    assert next(r for r in saved if r['run_id'] == row['run_id'])['notes'] == '保留评分'
