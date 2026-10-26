"""Runner provenance, host controls and blank human fields, without a provider."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_answer_agent import turn

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('social_runner', ROOT / 'scripts/evaluate-conversation-social.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def cases():
    return json.loads(runner.FIXTURES.read_text())['cases']


def test_new_fixtures_have_frozen_decisions_valid_sources_and_platform_metadata():
    rows = cases()
    assert len(rows) == len({c['id'] for c in rows}) == 24
    assert len({c['family'] for c in rows}) == 12
    assert sum(c['decision'] == 'speak' for c in rows) == 20
    for case in rows:
        targets, content, prompt = runner.prepare_case(case)
        assert prompt.view_refs and content.point == case['point']
        assert targets.reply_required == case['real_at']
        assert bool(targets.mentioned_ids) == case['real_at']
        assert bool(targets.quoted_message_ids) == bool(case['quoted_message'])
        assert case['decision'] != 'silence' or not targets.reply_required


def test_dry_run_does_not_read_credentials_or_call_provider(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('dry_run_external_access')
    monkeypatch.setattr(runner.config_utils, 'load_dotenv', forbidden)
    monkeypatch.setattr(runner.native_chat, 'complete', forbidden)
    out = tmp_path / 'study'
    asyncio.run(runner.main(['--output-dir', str(out)]))
    assert not (out / 'responses.jsonl').exists()
    assert len(json.loads((out / 'prepared-inputs.json').read_text())) == 24
    conditions = json.loads((out / 'conditions.json').read_text())
    assert conditions['live'] is False and conditions['source_sha256']
    with pytest.raises(FileExistsError):
        asyncio.run(runner.main(['--output-dir', str(out)]))


def test_controlled_runner_counts_host_silence_separately_and_blinds_action(tmp_path, monkeypatch):
    calls = []
    async def complete(messages, tools, **kwargs):
        calls.append(kwargs)
        accepted = any(m.get('role') == 'tool' and '计划已接受' in m.get('content', '') for m in messages)
        if accepted:
            return turn('虚构的完整回应。')
        plan = tools[0]['function']['parameters']['properties']['turn_plan']
        value = {k: v['enum'][0] for k, v in plan['properties'].items() if k in {'point', 'focus_refs', 'unresolved'}}
        if 'action' in plan['properties']:
            value.update(action='acknowledge', addressee={'kind': 'group', 'ref': ''})
        return turn(calls=[('choose_delivery', {'turn_plan': value})])
    monkeypatch.setattr(runner.native_chat, 'complete', complete)
    rows = cases(); prepared = [runner.prepare_case(c) for c in rows]
    route = SimpleNamespace(primary_base_url='https://example.invalid', primary_model='invented', primary_api_key_env='UNUSED')
    results = asyncio.run(runner.evaluate(rows, prepared, route, tmp_path))
    summary = runner.summarize(results)
    for arm in ('baseline', 'candidate'):
        assert summary[arm]['completed_speech'] == 20
        assert summary[arm]['host_silence_controls'] == 4
        assert summary[arm]['model_calls'] == 40 and summary[arm]['failed'] == 0
    assert summary['semantic_gate'] == 'not_evaluated' and len(calls) == 80
    review, mapping = runner.review_packets(rows, results)
    assert len(review) == len(mapping) == 24
    for packet in review:
        assert all(v is None for k, v in packet['human'].items() if k != 'notes')
        assert 'model_declared_action' not in str(packet)
        assert packet['human']['notes'] == ''


@pytest.mark.parametrize("failure", [None, OSError, asyncio.CancelledError])
def test_runner_restores_process_umask_even_on_failure_or_cancellation(tmp_path, monkeypatch, failure):
    async def operation(args):
        probe = tmp_path / "private-probe"
        probe.write_text("invented")
        assert probe.stat().st_mode & 0o777 == 0o600
        if failure:
            raise failure()
    monkeypatch.setattr(runner, '_run', operation)
    previous = os.umask(0o022)
    try:
        if failure:
            with pytest.raises(failure):
                asyncio.run(runner.main(['--output-dir', str(tmp_path / 'unused')]))
        else:
            asyncio.run(runner.main(['--output-dir', str(tmp_path / 'unused')]))
        probe = tmp_path / 'after-run'
        probe.write_text('invented')
        assert probe.stat().st_mode & 0o777 == 0o644
    finally:
        os.umask(previous)
