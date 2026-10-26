"""C1 repair feedback, with real validators and invented-only runner faults."""
import asyncio
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from qq_hermes_bridge import conversation_controller as cc, conversation_social_study as study
from qq_hermes_bridge.conversation_plan_repair import RepairController
from test_answer_agent import turn
from test_conversation_controller import run, submit
from test_conversation_social_plan import targets
from test_conversation_social_study_runner import runner


def repair_cases():
    return json.loads(runner.REPAIR_FIXTURES.read_text())['cases']


def good_plan(content):
    return {'turn_plan': {**content.payload(), 'action': 'answer',
                         'addressee': {'kind': 'person', 'ref': 'acct:222'}}}


@pytest.mark.parametrize('fault,cue', [
    ('json', '括号配对'), ('duplicate_key', '重复字段'), ('mixed_body', '不能带正文'),
    ('fixed_refs', '必须与宿主提供的值完全相同'), ('recipient_conflict', '指向不同对象'),
    ('action', '主动作名称'),
])
def test_feedback_changes_only_rejection_text_and_preserves_one_repair(fault, cue):
    case = next(c for c in repair_cases() if c.get('injected_fault') == fault)
    t, content, prompt = runner.prepare_case(case)
    results = []
    for cls in (study.Candidate, study.RepairCandidate):
        state = cls(t, content=content, view_refs=prompt.view_refs, fixed_decision='speak')
        bad = runner.injected_turn(case, content, t)
        original = deepcopy(bad.message)
        result, seen, executed, _ = run([bad, submit(good_plan(content)), turn('已知的位置。')], state=state)
        assert result.text and result.rounds == 3 and state.repairs == 1 and not executed
        assert bad.message == original
        assert state.plan.point == content.point and state.plan.focus_refs == content.focus_refs
        feedback = [m['content'] for m in seen[1][0] if m['role'] == 'tool'][-1]
        results.append((seen[0], feedback))
        state = cls(t, content=content, view_refs=prompt.view_refs, fixed_decision='speak')
        failed, attempts, _, _ = run([bad, bad, submit(good_plan(content)), turn('不可到达')], state=state)
        assert not failed.text and failed.delivery is None and len(attempts) == 2
        assert state.plan is None and state.repairs == 1
    assert results[0][1] == cc.REPAIR and cue in results[1][1]
    # Schema and material are identical before the rejected submission.
    assert results[0][0][:3] == results[1][0][:3]


@pytest.mark.parametrize('error', [
    ValueError('private prompt and https://example.invalid/secret'),
    ValueError('social_action', 'private-extra'), KeyError('social_action'), TypeError('private'),
    json.JSONDecodeError('private-message', 'private-source-text', 0),
])
def test_feedback_never_renders_raw_exceptions_or_json(error):
    note = RepairController(targets()).repair_note(error)
    assert 'private' not in note and 'https://' not in note
    if not isinstance(error, json.JSONDecodeError):
        assert note == cc.REPAIR
    assert cc.Controller(targets()).repair_note(error) == cc.REPAIR


def test_unknown_value_error_subclass_is_not_interpreted():
    class PrivateError(ValueError):
        def __str__(self):
            raise AssertionError('must not stringify errors')
    assert RepairController(targets()).repair_note(PrivateError('social_action')) == cc.REPAIR


def test_no_error_requests_have_identical_protocols_and_outputs():
    content = study.FrozenContent('虚构固定内容。')
    outcomes = []
    for cls in (study.Candidate, study.RepairCandidate):
        state = cls(targets(), content=content, fixed_decision='speak')
        result, seen, _, _ = run([submit(good_plan(content)), turn('固定回应。')], state=state)
        outcomes.append((result.text, result.delivery, [v[:3] for v in seen]))
    assert outcomes[0] == outcomes[1]


def test_repair_does_not_bypass_revocation_or_extend_round_budget():
    case = next(c for c in repair_cases() if c.get('injected_fault') == 'json')
    t, content, prompt = runner.prepare_case(case)
    state = study.RepairCandidate(t, content=content, fixed_decision='speak')
    bad = runner.injected_turn(case, content, t)
    result, seen, _, _ = run([bad, submit(good_plan(content)), turn('无额外回合')], state=state, max_rounds=2)
    assert not result.text and len(seen) == 2 and state.plan is not None
    available = True
    state = study.RepairCandidate(t, content=content, fixed_decision='speak', available=lambda: available)
    def revoke(n):
        nonlocal available
        if n == 2:
            available = False
    result, seen, _, _ = run([bad, submit(good_plan(content)), turn('不可发送')], state=state, complete_hook=revoke)
    assert result.reason == 'controller_source_changed' and not result.text and len(seen) == 2


def test_feedback_requires_c_contract_and_does_not_change_b_study():
    async def complete(*_):
        raise AssertionError('must fail before provider')
    with pytest.raises(ValueError, match='study_repair_requires_social_plan'):
        asyncio.run(study.run([], targets=targets(), content=study.FrozenContent('已知。'),
            decision='speak', candidate=False, repair_feedback=True, complete=complete,
            accept=bool, repair=lambda _: '修正'))


def test_new_study_has_disjoint_inputs_and_explicit_fault_cohort():
    cases = repair_cases()
    assert len(cases) == len({c['id'] for c in cases}) == 36
    assert sum(bool(c.get('injected_fault')) for c in cases) == 12
    assert sum(c['decision'] == 'silence' for c in cases) == 4
    old = json.loads(runner.FIXTURES.read_text())['cases']
    assert not {c['point'] for c in cases} & {c['point'] for c in old}
    for case in cases:
        t, content, _ = runner.prepare_case(case)
        fault = runner.injected_turn(case, content, t)
        assert bool(fault) == bool(case.get('injected_fault'))
        if fault:
            assert fault.output_tokens == 1 and case['decision'] == 'speak'


def test_unknown_or_silent_fault_fails_before_requests():
    case = repair_cases()[0]
    t, content, _ = runner.prepare_case(case)
    with pytest.raises(ValueError, match='study_unknown_fault'):
        runner.injected_turn({**case, 'injected_fault': 'unregistered'}, content, t)
    with pytest.raises(ValueError, match='study_fault_requires_speech'):
        runner.injected_turn({**case, 'injected_fault': 'json', 'decision': 'silence'}, content, t)


def test_paired_repair_study_counts_synthetic_turns_separately(tmp_path, monkeypatch):
    calls = []
    async def complete(messages, tools, **kwargs):
        calls.append(deepcopy(messages))
        if any(m.get('role') == 'tool' and '计划已接受' in m.get('content', '') for m in messages):
            return turn('虚构位置。')
        schema = tools[0]['function']['parameters']['properties']['turn_plan']['properties']
        value = {k: schema[k]['enum'][0] for k in ('point', 'focus_refs', 'unresolved')}
        value.update(action='answer', addressee={'kind': 'person', 'ref': 'acct:222'})
        return turn(calls=[('choose_delivery', {'turn_plan': value})])
    monkeypatch.setattr(runner.native_chat, 'complete', complete)
    cases = [c for c in repair_cases() if c.get('injected_fault')]
    prepared = [runner.prepare_case(c) for c in cases]
    route = SimpleNamespace(primary_base_url='https://example.invalid', primary_model='invented', primary_api_key_env='UNUSED')
    results = asyncio.run(runner.evaluate(cases, prepared, route, tmp_path, repair_study=True))
    summary = runner.summarize(results)
    for arm in ('baseline', 'candidate'):
        assert summary[arm]['completed_speech'] == 12 and summary[arm]['synthetic_turns'] == 12
        assert summary[arm]['model_calls'] == 24 and summary[arm]['repairs'] == 12
        assert summary[arm]['output_tokens'] == summary[arm]['provider_output_tokens'] + 12
    assert len(calls) == 48 and all(r['cohort'] == 'injected' for r in results)
    review, _ = runner.review_packets(cases, results)
    assert all(value is None for p in review for k, value in p['human'].items() if k != 'notes')


def test_repair_profile_preflight_is_offline_and_freezes_cohort_conditions(tmp_path, monkeypatch):
    def forbidden(*_, **__):
        raise AssertionError('preflight_must_not_access_provider_or_credentials')
    monkeypatch.setattr(runner.config_utils, 'load_dotenv', forbidden)
    monkeypatch.setattr(runner.native_chat, 'complete', forbidden)
    out = tmp_path / 'repair-study'
    asyncio.run(runner.main(['--study', 'repair', '--output-dir', str(out)]))
    conditions = json.loads((out / 'conditions.json').read_text())
    assert conditions['study'] == 'repair' and conditions['synthetic_fault_cases'] == 12
    assert conditions['assigned_speech'] == 32 and conditions['assigned_silence_controls'] == 4
    assert conditions['baseline'] == 'C with original generic rejection feedback'
    assert len(json.loads((out / 'prepared-inputs.json').read_text())) == 36
    assert not (out / 'responses.jsonl').exists()
