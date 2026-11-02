#!/usr/bin/env python3
"""D2c workflow diagnostics / D2e integrated handoff candidate; offline only."""
from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('workflow_probe', ROOT/'scripts/probe-subagent.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
study = probe.study
from qq_hermes_bridge.answer_policy import CONCISE_DELEGATION_POLICY as DELEGATION_POLICY


def sources():
    result = probe.imported_sources()
    result[str(Path(__file__).resolve().relative_to(ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


def offered(messages, arm):
    """Legacy control removes only this experiment's block from a private copy."""
    result = deepcopy(messages)
    if arm == 'direct':
        for message in result:
            if message.get('role') == 'system':
                message['content'] = message['content'].replace('\n\n' + DELEGATION_POLICY, '')
    return result


def validate(out):
    manifest = study.load_frozen(out)
    if manifest.get('experiment') not in {'D2c_workflow','D2e_handoff','D2f_fixed_execution'} or manifest['source_hashes'] != sources():
        raise ValueError('study_sources_changed')
    _, settings = study.route()
    if settings != manifest['settings'] or study.persona() != manifest['persona']:
        raise ValueError('study_settings_changed')
    return manifest


def freeze(out, *, stage='probe', diagnostic=None):
    if stage not in {'probe','comparison','release','execution'}:
        raise ValueError('unknown_stage')
    _, settings = study.route()
    previous = None
    if stage == 'comparison':
        if diagnostic is None:
            raise ValueError('requested_diagnostic_required')
        old = validate(diagnostic)
        report = summarize(diagnostic)
        if old['stage'] != 'probe' or not report['diagnostic_pass']:
            raise ValueError('requested_diagnostic_not_passed')
        previous = old['freeze_sha256']
    cases = probe.cases() if stage == 'probe' else study.read(study.FIXTURE)['cases']
    if stage != 'probe':
        study.validate_cases(cases)
    rng = random.Random(20261030)
    assignments = {}
    for kind in sorted({c['kind'] for c in cases}):
        ids = [c['id'] for c in cases if c['kind'] == kind]
        rng.shuffle(ids)
        displays = [i % 2 for i in range(len(ids))]
        rng.shuffle(displays)
        for i, ident in enumerate(ids):
            assignments[ident] = {'execution':list(study.ARMS[::(-1 if i % 2 else 1)]),
                                  'display':list(study.ARMS[::(-1 if displays[i] else 1)])}
    # Four requested probes have singleton classes: balance their execution globally.
    if stage == 'probe':
        for i, case in enumerate(cases):
            assignments[case['id']]['execution'] = list(study.ARMS[::(-1 if i % 2 else 1)])
    order = [c['id'] for c in cases]
    rng.shuffle(order)
    manifest = {'experiment':{'release':'D2e_handoff','execution':'D2f_fixed_execution'}.get(stage,'D2c_workflow'), 'version':1, 'stage':stage,
        'diagnostic_sha256':previous, 'cases':cases, 'settings':settings, 'persona':study.persona(),
        'policy':DELEGATION_POLICY, 'limits':study.LIMITS, 'gates':study.GATES,
        'source_hashes':sources(), 'assignments':assignments, 'order':order,
        'control':'legacy_delegation' if stage == 'probe' else 'no_delegation',
        'max_provider_attempts':len(cases)*2*11, 'quality_labels':'human_only',
        'dataset_status':'requested_diagnostic' if stage == 'probe' else 'reused_not_unseen'}
    if stage == 'execution':
        manifest['fixed_tasks'] = {c['id']:{'task':c['current'], 'context_refs':['current'],
            'tools':['web_search','read_url','read_evidence','read_shared_message']}
            for c in cases if c['kind']!='chat'}
        manifest['interpretation'] = 'execution_only_not_autonomous_selection_or_rollout'
    manifest['freeze_sha256'] = study.digest(manifest)
    out.mkdir(parents=True, exist_ok=False)
    os.chmod(out, 0o700)
    (out/'results').mkdir()
    study.write(out/'freeze.json', manifest, exclusive=True)
    print(json.dumps({'stage':stage, 'arms':len(cases)*2, 'live_calls':0,
                      'freeze_sha256':manifest['freeze_sha256']}), flush=True)


async def run(out):
    manifest = validate(out)
    config, _ = study.route()
    study.model_usage.configure(None)
    lock = out/'running.lock'
    with lock.open('x') as stream:
        stream.write(str(os.getpid()))
    semaphore = asyncio.Semaphore(2)
    cases = {c['id']:c for c in manifest['cases']}

    async def pair(ident):
        async with semaphore:
            for arm in manifest['assignments'][ident]['execution']:
                path = out/'results'/f'{ident}-{arm}.json'
                if path.exists():
                    continue
                marker = path.with_suffix('.started')
                if marker.exists():
                    study.write(path, {'status':'interrupted', 'reply':'', 'seconds':None,
                        'reason':'attempt_previously_started', 'ledger':None, 'calls':[],
                        'tasks':[], 'delegated':None}, exclusive=True)
                    continue
                study.write(marker, {'freeze_sha256':manifest['freeze_sha256']}, exclusive=True)
                seen = []
                async def complete(messages, schemas, **kwargs):
                    prepared = offered(messages, arm)
                    seen.append({'delegate_offered':any(s['function']['name']=='delegate_task' for s in schemas),
                        'workflow_present':any(DELEGATION_POLICY in str(m.get('content','')) for m in prepared)})
                    return await study.native_chat.complete(prepared, schemas, **kwargs)
                runtime_arm = 'delegate' if manifest['stage']=='probe' else arm
                result = await study.run_arm(cases[ident], runtime_arm, manifest['persona'], config,
                                             transport_complete=complete,
                                             **({'fixed_task':manifest['fixed_tasks'][ident]}
                                                if manifest['stage']=='execution' and arm=='delegate' and ident in manifest['fixed_tasks'] else {}))
                result['workflow_turns'] = seen
                study.write(path, result, exclusive=True)
            print(json.dumps({'completed_arms':len(list((out/'results').glob('*.json'))),
                              'total_arms':len(cases)*2}), flush=True)
    try:
        await asyncio.gather(*(pair(ident) for ident in manifest['order']))
        audit = {'freeze_sha256':manifest['freeze_sha256'], 'sources_match':sources()==manifest['source_hashes']}
        study.write(out/'source-audit.json', audit)
        if not audit['sources_match']:
            raise ValueError('study_sources_changed')
    finally:
        lock.unlink(missing_ok=True)


def summarize(out):
    study.summarize(out)
    report = study.read(out/'summary.json')
    manifest = study.load_frozen(out)
    report['original_collector_matches'] = report['current_sources_match_freeze']
    report['current_sources_match_freeze'] = sources()==manifest['source_hashes']
    audit = study.read(out/'source-audit.json') if (out/'source-audit.json').exists() else {}
    report['run_end_sources_match'] = audit.get('sources_match') is True and audit.get('freeze_sha256')==manifest['freeze_sha256']
    results = study.all_results(out, manifest)
    for arm in study.ARMS:
        report['arms'][arm]['worker_completed'] = sum(any(t['status']=='completed' for t in r.get('tasks',[]))
            for (ident,a),r in results.items() if a==arm)
    a, b = (report['arms'][arm] for arm in study.ARMS)
    report['stage'] = manifest['stage']
    report['fixed_worker_requests'] = sum(r.get('fixed_worker_requested') is True for r in results.values())
    report['autonomous_selection_evaluated'] = manifest['stage'] not in {'probe','execution'}
    report['diagnostic_pass'] = bool(manifest['stage']=='probe' and b['worker_completed']>=3
        and b['worker_completed']>a['worker_completed'] and b['outcomes']=={'speak':4}
        and all(r[k]==0 for r in (a,b) for k in ('deadline_exceeded','ledger_violations','resource_unknown_arms'))
        and report['current_sources_match_freeze'] and report['run_end_sources_match'])
    report['automatic_gate_candidate'] = False
    report['d3_eligible'] = False
    study.write(out/'summary.json', report)
    print(json.dumps({'stage':manifest['stage'], 'diagnostic_pass':report['diagnostic_pass'],
                      'arms':report['arms'], 'human_gate':report['human_gate']}), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['freeze','run','export','summarize'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stage', choices=['probe','comparison','release','execution'], default='probe')
    parser.add_argument('--diagnostic', type=Path)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    if args.action == 'freeze':
        freeze(args.output, stage=args.stage, diagnostic=args.diagnostic)
    elif args.action == 'run':
        if not args.live:
            parser.error('run requires --live')
        asyncio.run(run(args.output))
    elif args.action == 'export':
        if validate(args.output)['stage'] == 'probe':
            parser.error('requested diagnostics are not autonomous quality review')
        study.export(args.output)
    else:
        summarize(args.output)
