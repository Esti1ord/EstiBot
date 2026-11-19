"""Invented offline probes: persistence, fairness, grading and no real tools."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import model_day_probe as probe, model_client, native_chat


@pytest.fixture
def route():
    return SimpleNamespace(primary_base_url='https://example.test/v1', primary_api_key_env='SYNTHETIC_KEY')


def cfg():
    return model_client.OpenAICompatibleTextConfig('https://example.test/v1', 'invented', 'SYNTHETIC_KEY', 45, max_output_tokens=256)


def ok(text, calls=None):
    message = {'role': 'assistant', 'content': text}
    if calls:
        message['tool_calls'] = calls
    return native_chat.Turn(True, message, diagnostics={'prompt_tokens': 40, 'completion_tokens': 10, 'cached_input_tokens': 32})


def call(name='stat', args='{}'):
    return {'id': 'invented-call', 'type': 'function', 'function': {'name': name, 'arguments': args}}


def test_fixtures_are_bounded_with_final_evidence_and_varied_calculation():
    for case in probe.CASES:
        messages, _, expected = probe.fixture(case, 0)
        assert len(messages) == 2 and expected
        assert len(messages[-1]['content']) < 40000
    text = probe.fixture('long_context', 2)[0][-1]['content']
    assert len(text) > 20000 and '最终更新' in text and '14:32' in text and '09:15' in text
    assert probe.fixture('arithmetic', 0)[2] == {'total': 63.75, 'change': 36.25}
    assert probe.fixture('arithmetic', 1)[2] != probe.fixture('arithmetic', 0)[2]


def test_order_balances_first_model_and_workload():
    models = list(probe.MODELS)
    all_orders = [list(probe.order(models, slot)) for slot in range(4)]
    for order in all_orders:
        assert len(order) == 16 and len(set(order)) == 16
    assert len({order[0][0] for order in all_orders}) == 4
    for case in probe.CASES:
        assert len({next(model for name, model in order if name == case) for order in all_orders}) == 4


@pytest.mark.parametrize('change', ['wrong', 'fenced', 'truncated', 'tool', 'failed'])
def test_json_grade_rejects_wrong_or_unusable_answers(change):
    expected = {'total': 63.75, 'change': 36.25}
    turn = ok(json.dumps(expected))
    assert probe.json_matches(turn, expected)
    if change == 'wrong':
        turn = ok('{"total":63.75,"change":99}')
    elif change == 'fenced':
        turn = ok('```json\n' + json.dumps(expected) + '\n```')
    elif change == 'truncated':
        turn = replace(turn, truncated=True)
    elif change == 'tool':
        turn = ok(json.dumps(expected), [call()])
    else:
        turn = native_chat.Turn(False, reason='timeout')
    assert not probe.json_matches(turn, expected)


def test_native_tool_roundtrip_uses_schema_and_stub_result_only():
    requests = []
    async def complete(messages, schemas, *, config, allow_tools):
        requests.append((list(messages), schemas, config, allow_tools))
        return ok('', [call()]) if len(requests) == 1 else ok('probe-model-3')
    result, answers = asyncio.run(probe.trial('tool_roundtrip', 3, cfg(), gap_seconds=0, complete=complete))
    assert result['task_passed'] and result['within_primary_budget'] and len(result['calls']) == 2
    assert requests[0][1] is probe.action_tools.TOOLS
    assert requests[0][-1] is True and requests[1][-1] is False
    assert requests[1][0][3]['role'] == 'tool' and requests[1][0][3]['tool_call_id'] == 'invented-call'
    assert result['calls'][0]['cached_input_tokens'] == 32
    assert answers[0]['tools'] == ['stat']


@pytest.mark.parametrize('first', [ok('', [call('draw')]), ok('', [call(args='{"user":1}')]),
                                  ok('', [call(args='{bad')]), native_chat.Turn(False, reason='timeout')])
def test_bad_first_turn_never_dispatches_or_retries(first):
    attempts = []
    async def complete(*args, **kwargs):
        attempts.append(1)
        return first
    result, _ = asyncio.run(probe.trial('tool_roundtrip', 0, cfg(), complete=complete))
    assert not result['task_passed'] and len(attempts) == 1


def test_safe_results_exclude_provider_error_and_private_fields():
    async def complete(*args, **kwargs):
        return native_chat.Turn(False, reason='http_status', diagnostics={
            'http_status': 503, 'provider_error': 'private-url private-key', 'provider_error_type': 'private'})
    result, answers = asyncio.run(probe.trial('arithmetic', 0, cfg(), complete=complete))
    assert result['calls'][0]['http_status'] == 503
    assert 'private' not in json.dumps(result) + json.dumps(answers)


def test_separate_timeliness_from_correctness(monkeypatch):
    clock = iter([0, 0, 20, 20])
    monkeypatch.setattr(probe.time, 'monotonic', lambda: next(clock))
    async def complete(*args, **kwargs):
        return ok('{"total":63.75,"change":36.25}')
    # Use a running loop created before patching monotonic's clock consumer.
    # Instead of asyncio.run (which uses monotonic), drive this no-await coroutine.
    coroutine = probe.trial('arithmetic', 0, cfg(), complete=complete)
    with pytest.raises(StopIteration) as done:
        coroutine.send(None)
    result, _ = done.value.value
    assert result['task_passed'] and result['transport_ok'] and not result['within_primary_budget']


def test_report_accounts_for_failures_unfinished_and_hour_bins(route):
    plan = probe.make_plan(route, models=['a'], rounds=1, interval=1800, now=0)
    base = {'slot': 0, 'case': 'arithmetic', 'model': 'a', 'started_at': 0}
    rows = [{'event': 'result', **base, 'calls': [{'seconds': 20, 'ok': True, 'truncated': False,
             'reason': '', 'prompt_tokens': 40, 'completion_tokens': 10}], 'task_passed': True,
             'transport_ok': True, 'within_primary_budget': False},
            {'event': 'started', **base, 'case': 'attribution'}]
    r = probe.report(plan, rows, now=2000)
    assert r['status'] == 'incomplete' and r['coverage'] == .5
    m = r['models']['a']
    assert m['unfinished'] == 1 and m['task_pass_rate'] == .5 and m['usable_at_17s_rate'] == 0
    assert m['successful_call_p50_seconds'] == 20
    assert m['by_hour']['8']['trials'] == 2
    assert m['by_case']['tool_roundtrip']['trials'] == 0


def test_runner_resumes_without_retries_or_catchup(tmp_path, monkeypatch, route):
    plan = probe.make_plan(route, models=['a', 'b'], rounds=3, interval=10, now=100)
    plan['gap_seconds'] = 0
    clock = [111.0]  # Entire slot zero has been missed.
    monkeypatch.setattr(probe.time, 'time', lambda: clock[0])
    async def sleep(seconds):
        clock[0] += seconds
    monkeypatch.setattr(probe.asyncio, 'sleep', sleep)
    called = []
    async def trial(case, slot, config, **kwargs):
        called.append((slot, case, config.model))
        return {'calls': [], 'task_passed': False, 'transport_ok': False,
                'within_primary_budget': False, 'seconds': 0}, []
    monkeypatch.setattr(probe, 'trial', trial)
    probe.append(tmp_path / 'results.jsonl', {'event': 'started', 'slot': 1,
                 'case': 'attribution', 'model': 'a', 'started_at': 110})
    asyncio.run(probe.run(tmp_path, plan, route))
    assert len(called) == 15 and all(slot > 0 for slot, _, _ in called)
    assert (1, 'attribution', 'a') not in called
    r = json.loads((tmp_path / 'summary.json').read_text())
    assert r['status'] == 'incomplete' and clock[0] == 130
    asyncio.run(probe.run(tmp_path, plan, route))
    assert len(called) == 15


def test_torn_tail_read_does_not_erase_previous_results(tmp_path):
    path = tmp_path / 'results.jsonl'
    path.write_text('{"event":"example"}\n{"torn"')
    assert probe.events(path) == [{'event': 'example'}]
    path.write_text('{bad\n{"event":"example"}\n')
    with pytest.raises(ValueError):
        probe.events(path)


def test_dry_run_has_no_provider_calls_or_output_directory(tmp_path, monkeypatch, route, capsys):
    monkeypatch.setattr(probe.config_utils, 'load_dotenv', lambda _: None)
    monkeypatch.setattr(probe.model_routing, 'load_model_routing_config', lambda: route)
    directory = tmp_path / 'new'
    assert probe.main(['--output-dir', str(directory)]) == 0
    assert not directory.exists()
    plan = json.loads(capsys.readouterr().out)
    assert plan['max_http_calls'] == 960 and plan['provider_calls'] == 0
    assert plan['models'] == ['GLM-5.3-Flash', 'DeepSeek-V4.1-Flash', 'Kimi-K3.1-Pro', 'Qwen3.8-Flash-Next-FP8']
    assert 'example.test' not in json.dumps(plan) and 'SYNTHETIC_KEY' not in json.dumps(plan)


def test_cli_rejects_unbounded_load(tmp_path):
    with pytest.raises(SystemExit):
        probe.main(['--output-dir', str(tmp_path), '--interval-seconds', '1'])


def test_live_resume_freezes_config_and_disables_production_ledger(tmp_path, monkeypatch, route):
    monkeypatch.setattr(probe.config_utils, 'load_dotenv', lambda _: None)
    monkeypatch.setattr(probe.model_routing, 'load_model_routing_config', lambda: route)
    monkeypatch.setenv('SYNTHETIC_KEY', 'invented')
    configured, plans = [], []
    monkeypatch.setattr(probe.model_usage, 'configure', configured.append)
    async def run(directory, plan, route):
        plans.append(plan)
    monkeypatch.setattr(probe, 'run', run)
    args = ['--live', '--output-dir', str(tmp_path)]
    assert probe.main(args) == 0
    assert probe.main(args) == 0
    assert configured == [None, None] and plans[0] == plans[1]
    with pytest.raises(SystemExit):
        probe.main(args + ['--timeout-seconds', '60'])
    assert len(plans) == 2


def test_report_only_never_loads_credentials(tmp_path, monkeypatch, route):
    plan = probe.make_plan(route, now=0)
    (tmp_path / 'manifest.json').write_text(json.dumps(plan))
    def forbidden(*args):
        pytest.fail('report must not load credentials or call providers')
    monkeypatch.setattr(probe.config_utils, 'load_dotenv', forbidden)
    assert probe.main(['--report', '--output-dir', str(tmp_path)]) == 0
    result = json.loads((tmp_path / 'summary.json').read_text())
    assert result['status'] == 'incomplete' and result['coverage'] == 0
