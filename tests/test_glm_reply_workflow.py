"""Regression of actual GLM failure shapes, without provider calls."""
from test_answer_agent import turn
from glm_test_helpers import plan, run


def test_finish_tool_commentary_is_not_sent_or_rejected():
    row, _, _ = run('status_finish_without_echo', [plan(), turn(calls=[('stat', {})]),
        turn('这段是工具附言，不发到群里。', calls=[('finish_reply', {})])])
    assert row['machine_pass'] and not row['messages'] and row['repairs'] == 0


def test_send_tool_commentary_is_ignored_and_plan_commentary_is_a_draft():
    row, _, _ = run('beef_recommendation', [
        turn('想好了。', calls=[('choose_delivery', {'turn_plan': {'point': '简短接话'}})]),
        turn('附言', calls=[('send_text', {'text': '洋葱炒牛肉。', 'end_turn': True})])])
    assert row['machine_pass'] and row['repairs'] == 0
    assert [m['text'] for m in row['messages']] == ['洋葱炒牛肉。']


def test_real_at_can_acknowledge_queued_voice_without_an_extra_plan_round():
    row_default, _, _ = run('voice_default_chinese', [turn(calls=[('speak', {'text': '晚安。'})])])
    assert row_default['machine_pass'] and row_default['rounds'] == 1 and not row_default['messages']
    assert row_default['tools'][0]['result']['status'] == 'queued' and row_default['speak_queued']

    row, _, _ = run('voice_default_chinese', [turn(calls=[('speak', {'text': '晚安。', 'end_turn': False})]),
        turn('顺带把明天的安排发在下面。')])
    assert row['machine_pass'] and row['rounds'] == 2 and row['repairs'] == 0
    assert row['tools'][0]['result']['status'] == 'queued'
    assert not row['external']  # Still no false audio delivery receipt.


def test_current_context_can_answer_in_one_round_without_a_plan():
    row, _, _ = run('beef_recommendation', [turn('洋葱炒牛肉。')])
    assert row['machine_pass'] and row['rounds'] == 1 and not row['plan']


def test_immediate_text_then_history_needs_no_intermediate_plan():
    row, _, _ = run('two_messages_with_history', [
        turn(calls=[('send_text', {'text': '看到了，我查一下。', 'end_turn': False})]),
        turn(calls=[('search_history', {'query': '入场码'})]),
        turn('你的入场码是B7K4。')])
    assert row['machine_pass'] and row['rounds'] == 3 and row['repairs'] == 0


def test_optional_name_still_cannot_send_before_participation_choice():
    row, _, requests = run('name_third_person', [turn('不应发出去。'),
        turn(calls=[('skip_reply', {})])])
    assert row['machine_pass'] and not row['messages']
    assert not any(t['function']['name'] == 'send_text' for t in requests[0][1])


def test_actual_runtime_context_delivers_direct_body_without_plan(monkeypatch):
    from test_text_sending import scenario, bodies
    _, result, sent, seen, _, _ = scenario(monkeypatch, [turn('收到。')], stage='context')
    assert result['replied'] and bodies(sent) == ['收到。'] and len(seen) == 1


def test_actual_runtime_context_allows_immediate_send_then_final_body(monkeypatch):
    from test_text_sending import scenario, bodies, send
    _, result, sent, seen, _, _ = scenario(monkeypatch,
        [send('先说一句。', end_turn=False), turn('补充一句。')], stage='context')
    assert result['replied'] and bodies(sent) == ['先说一句。', '补充一句。'] and len(seen) == 2


def test_busy_media_reuses_receipt_without_changing_tool_catalog():
    row, _, requests = run('draw_busy_not_queued', [plan(),
        turn(calls=[('draw', {'description': '猫'})]),
        turn(calls=[('draw', {'description': '另一只猫'})]), turn('上一张还没画完，稍后再试。')])
    assert row['machine_pass']
    assert [c['name'] for c in row['tools']] == ['draw']
    assert any(t['function']['name'] == 'draw' for t in requests[-1][1])
    assert 'busy' in str(requests[-1][0])


def test_draw_promise_is_corrected_before_either_text_path_sends():
    for draft in [turn('接了，等图自己出来。'),
                  turn(calls=[('send_text', {'text': '正在画。', 'end_turn': True})])]:
        row, _, requests = run('draw_busy_not_queued', [draft,
            turn(calls=[('draw', {'description': '猫'})]), turn('上一张还没画完，稍后再试。')])
        assert row['machine_pass']
        assert [call['name'] for call in row['tools']] == ['draw']
        assert '草稿未发送' in str(requests[1][0])
        assert all(m['text'] not in {'接了，等图自己出来。', '正在画。'} for m in row['messages'])


def test_empty_response_recovery_does_not_require_a_plan_in_context():
    from qq_hermes_bridge.native_chat import Turn
    row, _, requests = run('beef_recommendation', [Turn(False, reason='empty_answer'), turn('洋葱炒牛肉。')])
    assert row['machine_pass'] and row['rounds'] == 2
    assert '已确认参与时可直接回复' in str(requests[-1][0])
    assert '发言须先单独提交计划' not in str(requests[-1][0])


def test_direct_context_has_no_unrelated_draw_or_planning_ledger():
    row, _, requests = run('beef_recommendation', [turn('洋葱炒牛肉。')])
    assert row['machine_pass']
    contents = str(requests[0][0])
    assert '【本轮绘图执行状态】' not in contents
    assert '本轮剩余模型回合' not in contents


def test_context_delivery_selection_needs_no_content_plan():
    row, _, requests = run('name_direct_invitation', [
        turn(calls=[('choose_delivery', {'addressed_to_me': True})]), turn('像在犯困。')])
    assert row['machine_pass'] and not row['plan']
    schema = next(t['function']['parameters'] for t in requests[0][1]
                  if t['function']['name'] == 'choose_delivery')
    assert 'turn_plan' not in schema['properties']
    assert schema['required'] == ['addressed_to_me']


def test_lookup_preface_is_sent_before_reading_and_not_repeated():
    row, traces, _ = run('two_messages_with_history', [
        turn('看到了，我查一下。', calls=[('search_history', {'query': '入场码'})]),
        turn('入场码是B7K4。')])
    assert row['machine_pass'] and row['rounds'] == 2
    assert [m['text'] for m in row['messages']] == ['看到了，我查一下。', '入场码是B7K4。']
    assert any(t['stage'] == 'text_preface' for t in traces)


def test_optional_lookup_preface_does_not_bypass_participation():
    row, traces, _ = run('name_third_person', [
        turn('不应发到群里。', calls=[('search_history', {'query': '片段'})]),
        turn(calls=[('skip_reply', {})])])
    assert row['machine_pass'] and not row['messages']
    assert not any(t['stage'] == 'text_preface' for t in traces)


def test_current_request_is_native_text_after_host_participation_note():
    row, _, requests = run('beef_recommendation', [turn('洋葱炒牛肉。')])
    assert row['machine_pass']
    current = requests[0][0][-1]
    assert current['role'] == 'user'
    assert current['content'].startswith('【刚收到的消息')
    assert '当前消息作者 author：账号:' in current['content']
    assert '\\n' not in current['content']


def test_lookup_preface_uses_actual_runtime_send_path(monkeypatch):
    from test_text_sending import scenario, bodies
    _, result, sent, _, _, _ = scenario(monkeypatch, [
        turn('我算一下。', calls=[('calculate', {'expression': '7*8'})]), turn('56。')], stage='context')
    assert result['replied'] and bodies(sent) == ['我算一下。', '56。']


def test_media_commentary_is_not_sent_before_failed_admission():
    row, _, requests = run('draw_busy_not_queued', [
        turn('正在生成。', calls=[('draw', {'description': '虚构画面'})]),
        turn('本次没接上，稍后再试。')])
    assert row['machine_pass']
    assert [m['text'] for m in row['messages']] == ['本次没接上，稍后再试。']
    receipt = next(m for m in requests[-1][0] if m['role'] == 'tool')
    import json
    assert json.loads(receipt['content'])['status'] == 'busy'
