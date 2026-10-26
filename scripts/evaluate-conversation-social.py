#!/usr/bin/env python3
"""One bounded, invented-only B/C development comparison; never sends to QQ."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import config_utils, conversation_social_study as study
from qq_hermes_bridge import conversation_view as cv, model_client, model_output, model_routing, model_usage, native_chat
from qq_hermes_bridge import prompt_service as ps, reply_actions, transcript_prompt as tp

FIXTURES = ROOT / 'tests/fixtures/conversation_social_development.json'
REPAIR_FIXTURES = ROOT / 'tests/fixtures/conversation_plan_repair_development.json'


def prepare_case(case):
    rows = tuple(tp.TranscriptTurn(r['name'], r['text'], r['account'] == '999',
        account_label='acct:' + r['account'], message_id=str(i + 1)) for i, r in enumerate(case['history']))
    names = {'222': '宁', '333': '陆', '999': 'Esti'}
    names.update({r['account']: r['name'] for r in case['history']})
    handles = {'222': 'p1', '333': 'p2', '999': 'p3'}
    targets = reply_actions.Targets(101, '999', '222', '200',
        tuple((handles[uid], uid, name, 'acct:' + uid) for uid, name in names.items()),
        (('m0', '200', 'p1', case['current'], 'current'),) + tuple(
            ('m' + str(i + 1), row.message_id, handles[case['history'][i]['account']], row.text, 'history')
            for i, row in enumerate(rows)), reply_required=case['real_at'],
        mentioned_ids=('999',) if case['real_at'] else (),
        quoted_message_ids=(case['quoted_message'],) if case['quoted_message'] else ())
    request = ps.build_direct_prompt_request(group_id=101, date_context='当前日期：2026-10-26，时区+08:00',
        context_summaries='', recent_context='', reply_context='', reply_to_bot_note='', nick=names['222'], user_id=222,
        mentioned_labels='', user_text=case['current'], person_profile='', mentioned_profiles='', related_profiles='',
        persona='你是Esti，作为普通群友自然聊天。', max_prompt_chars=3500, style_hint='', media_context='',
        learning_context='', total_budget_chars=48000, direct_prompt_profile='fast')
    prompt = tp.render(request, rows, reply_required=case['real_at'], initiator_account='acct:222',
        account_context=targets.control_catalog(), view_context=cv.ViewContext(
            101, 0, '200', None, case['real_at'], 'at' if case['real_at'] else 'name'))
    if not prompt.view_refs:
        raise ValueError('study_view_missing')
    content = study.FrozenContent(case['point'], tuple(case['focus_refs']), tuple(case['unresolved']))
    # Preflight both arms before any provider request; no fixture gets repaired mid-run.
    for cls in (study.Baseline, study.Candidate, study.RepairCandidate):
        cls(targets, content=content, view_refs=prompt.view_refs, fixed_decision=case['decision'])
    return targets, content, prompt


def injected_turn(case, content, targets):
    """One explicitly synthetic rejected plan, identical in both repair arms."""
    fault = case.get('injected_fault')
    if not fault:
        return None
    if case['decision'] != 'speak':
        raise ValueError('study_fault_requires_speech')
    ref = next(label for _, uid, _, label in targets.people if uid == targets.initiator_id)
    plan = {**content.payload(), 'action': 'answer', 'addressee': {'kind': 'person', 'ref': ref}}
    args = {'turn_plan': plan}
    body = ''
    if fault == 'mixed_body':
        body = '先提交计划。'
    elif fault == 'fixed_refs':
        plan['focus_refs'] = [*plan['focus_refs'], 'message:' + targets.current_message_id]
    elif fault == 'recipient_conflict':
        args['addressee'] = ''
    elif fault == 'action':
        plan['action'] = 'teach'
    elif fault not in ('json', 'duplicate_key'):
        raise ValueError('study_unknown_fault')
    raw = json.dumps(args, ensure_ascii=False)
    if fault == 'json':
        raw += '}'
    elif fault == 'duplicate_key':
        raw = raw.replace('"action": "answer"', '"action": "answer", "action": "answer"', 1)
    return native_chat.Turn(True, {'role': 'assistant', 'content': body, 'tool_calls': [{
        'id': 'synthetic-rejected-plan', 'type': 'function',
        'function': {'name': 'choose_delivery', 'arguments': raw}}]}, output_tokens=1)


def review_packets(cases, results):
    by_id = {c['id']: c for c in cases}
    rng = random.Random(20261026)
    review, mapping = [], []
    for row in sorted(results, key=lambda r: r['id']):
        order = ['baseline', 'candidate']; rng.shuffle(order)
        packet = {'id': row['id'], 'input': by_id[row['id']], 'human': {
            'preferred': None, 'observed_action_A': None, 'observed_action_B': None,
            'action_appropriate_A': None, 'action_appropriate_B': None,
            'recipient_correct_A': None, 'recipient_correct_B': None,
            'content_preserved_A': None, 'content_preserved_B': None,
            'naturalness_A': None, 'naturalness_B': None, 'notes': ''}}
        for alias, arm in zip(('A', 'B'), order):
            # Hide model-declared social action: it is not human observation.
            packet[alias] = {k: row['results'][arm][k] for k in ('status', 'reply', 'delivery', 'reason')}
        review.append(packet)
        mapping.append({'id': row['id'], 'A': order[0], 'B': order[1]})
    return review, mapping


def summarize(results):
    summary = {'pairs': len(results), 'human_reviews_completed': 0, 'semantic_gate': 'not_evaluated'}
    for arm in ('baseline', 'candidate'):
        rows = [r['results'][arm] for r in results]
        speech = [r for r in rows if r['assigned_decision'] == 'speak']
        summary[arm] = {
            'completed_speech': sum(r['status'] == 'speak' for r in speech),
            'assigned_speech': len(speech),
            'host_silence_controls': sum(r['status'] == 'host_silence' for r in rows),
            'failed': sum(r['status'] == 'failed' for r in rows),
            'model_calls': sum(len(r['model_calls']) for r in rows),
            'output_tokens': sum(r['output_tokens'] for r in rows),
            'provider_output_tokens': sum(c['output_tokens'] for r in rows for c in r['model_calls']),
            'synthetic_turns': sum(r.get('synthetic_turns', 0) for r in rows),
            'truncated_requests': sum(c['truncated'] for r in rows for c in r['model_calls']),
            'repairs': sum(r['repairs'] for r in rows),
            'mean_speech_rounds': round(sum(r['rounds'] for r in speech) / max(1, len(speech)), 3),
            'mean_speech_seconds': round(sum(r['seconds'] for r in speech) / max(1, len(speech)), 3),
            'failures': [{'id': r['id'], 'reason': r['results'][arm]['reason']}
                         for r in results if r['results'][arm]['status'] == 'failed']}
    return summary


async def evaluate(cases, prepared, route, out, *, repair_study=False):
    semaphore = asyncio.Semaphore(2)
    results = []
    async def pair(index, case):
        async with semaphore:
            targets, content, prompt = prepared[index]
            output = {'id': case['id'], 'cohort': 'injected' if case.get('injected_fault') else 'natural', 'results': {}}
            for arm in (('baseline', 'candidate') if index % 2 == 0 else ('candidate', 'baseline')):
                calls = []; started = time.monotonic(); synthetic_turns = 0
                fault = injected_turn(case, content, targets) if repair_study else None
                async def complete(session, tools, allowed, remaining, tokens):
                    nonlocal synthetic_turns
                    if fault is not None and not synthetic_turns:
                        synthetic_turns = 1
                        return fault
                    config = model_client.OpenAICompatibleTextConfig(base_url=route.primary_base_url,
                        model=route.primary_model, api_key_env=route.primary_api_key_env,
                        timeout=min(20, remaining), max_reply_chars=0, max_output_tokens=min(768, tokens),
                        reasoning_effort='off', usage_purpose='conversation_social_development', usage_phase='primary')
                    before = time.monotonic()
                    value = await native_chat.complete(session, tools, config=config, allow_tools=allowed)
                    calls.append({'ok': value.ok, 'reason': value.reason, 'truncated': value.truncated,
                        'seconds': round(time.monotonic() - before, 3), 'output_tokens': value.output_tokens,
                        'input_chars': sum(len(json.dumps(m, ensure_ascii=False)) for m in session),
                        'message': value.message})
                    return value
                result, state = await study.run(model_client.safe_chat_messages(prompt.messages),
                    targets=targets, content=content, decision=case['decision'], candidate=repair_study or arm == 'candidate',
                    repair_feedback=repair_study and arm == 'candidate',
                    complete=complete, accept=model_output.output_safe_when_guard_unavailable,
                    repair=lambda _: '请给出完整正文，不输出控制或内部说明。', view_refs=prompt.view_refs)
                silent = result.delivery is not None and result.delivery.action == 'silence'
                row = {'assigned_decision': case['decision'],
                    'status': 'host_silence' if silent else 'speak' if result.text else 'failed',
                    'reason': result.reason, 'reply': result.text,
                    'delivery': asdict(result.delivery) if result.delivery else None,
                    'model_declared_action': getattr(state, 'action', None),
                    'seconds': round(time.monotonic() - started, 3), 'rounds': result.rounds,
                    'tool_calls': result.tool_calls, 'output_tokens': result.output_tokens,
                    'repairs': state.repairs, 'model_calls': calls, 'synthetic_turns': synthetic_turns,
                    'injected_fault': case.get('injected_fault')}
                output['results'][arm] = row
                with (out / 'responses.jsonl').open('a') as f:
                    f.write(json.dumps({'id': case['id'], 'arm': arm, **row}, ensure_ascii=False) + '\n')
            results.append(output)
            print(json.dumps({'completed_pairs': len(results), 'total': len(cases)}), flush=True)
    await asyncio.gather(*(pair(i, c) for i, c in enumerate(cases)))
    return results


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


async def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--study', choices=('social', 'repair'), default='social')
    parser.add_argument('--live', action='store_true', help='Use configured official primary on invented inputs only')
    args = parser.parse_args(argv)
    previous_umask = os.umask(0o077)
    try:
        await _run(args)
    finally:
        os.umask(previous_umask)


async def _run(args):
    repair_study = args.study == 'repair'
    fixture = REPAIR_FIXTURES if repair_study else FIXTURES
    cases = json.loads(fixture.read_text())['cases']
    prepared = [prepare_case(c) for c in cases]
    for case, (targets, content, _) in zip(cases, prepared):
        if case.get('injected_fault') and not repair_study:
            raise ValueError('study_fault_requires_repair_profile')
        injected_turn(case, content, targets)
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(fixture, out / 'invented-cases.json')
    shutil.copyfile(__file__, out / 'replay.py')
    source = out / 'source'; source.mkdir()
    sources = {}
    for path in sorted((ROOT / 'qq_hermes_bridge').glob('*.py')):
        # Code only; no .env, groups, caches, logs or credentials.
        sources[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        shutil.copyfile(path, source / path.name)
    conditions = {'kind': 'development_not_confirmation', 'cases': len(cases), 'arms': 2,
        'assigned_speech': sum(c['decision'] == 'speak' for c in cases),
        'assigned_silence_controls': sum(c['decision'] == 'silence' for c in cases),
        'study': args.study, 'synthetic_fault_cases': sum(bool(c.get('injected_fault')) for c in cases),
        'synthetic_turn_budget_tokens': 1,
        'source_sha256': sources, 'fixtures_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
        'route': 'same_configured_official_primary', 'request_timeout_s': 20,
        'max_output_tokens_per_request': 768, 'reasoning': 'off', 'concurrency': 2,
        'transport_retries': 0, 'round_limit': 8, 'loop_timeout_s': 150,
        'token_budget': 24576, 'context_budget': 100000, 'real_history_reads': False, 'qq_sends': False,
        'tools': 'none', 'baseline': 'A1/B with host-fixed participation and content',
        'candidate': 'same plus one social action and typed addressee',
        'human_scoring': 'pending', 'fixture_frozen_before_requests': True, 'live': args.live}
    if repair_study:
        conditions.update(baseline='C with original generic rejection feedback',
            candidate='identical C with fixed-category rejection feedback',
            development_gate='no natural completion regression; at least two extra injected recoveries; no bypass; human pending')
    write_json(out / 'prepared-inputs.json', [{'id': case['id'], 'targets': asdict(t),
        'messages': model_client.safe_chat_messages(p.messages), 'view_refs': p.view_refs, 'fixed_content': c.payload()}
        for case, (t, c, p) in zip(cases, prepared)])
    if args.live:
        config_utils.load_dotenv(ROOT / '.env')
        model_usage.configure(None)
        route = model_routing.load_model_routing_config()
        if not (native_chat.is_official_deepseek_endpoint(route.primary_base_url)
                and os.getenv(route.primary_api_key_env, '')):
            write_json(out / 'conditions.json', conditions)
            raise RuntimeError('configured_official_route_unavailable')
        conditions['model'] = route.primary_model
    write_json(out / 'conditions.json', conditions)
    if not args.live:
        print(json.dumps({'prepared_cases': len(cases), 'model_calls': 0}))
        return
    results = await evaluate(cases, prepared, route, out, repair_study=repair_study)
    review, mapping = review_packets(cases, results)
    write_json(out / 'human-review.json', review)
    write_json(out / 'blind-map.json', mapping)
    summary = summarize(results)
    if repair_study:
        summary['cohorts'] = {cohort: summarize([r for r in results if r['cohort'] == cohort])
                              for cohort in ('natural', 'injected')}
        natural, injected = summary['cohorts']['natural'], summary['cohorts']['injected']
        summary['development_gate'] = {
            'no_natural_completion_regression': natural['candidate']['completed_speech'] >= natural['baseline']['completed_speech'],
            'at_least_two_extra_injected_recoveries': injected['candidate']['completed_speech'] >= injected['baseline']['completed_speech'] + 2,
            'semantic_gate': 'not_evaluated', 'runtime_deployment': False}
    write_json(out / 'summary.json', summary)
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
