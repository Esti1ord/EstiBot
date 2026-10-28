#!/usr/bin/env python3
"""D2g worker-only round-state comparison; never autonomous or release evidence."""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import replace
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import time

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('finish_probe',ROOT/'scripts/probe-subagent.py')
probe=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
study=probe.study
ARMS=('legacy','round_state')


def messages_for(messages,arm):
    # Only host scheduler messages created by the worker are removed in control.
    return [dict(m) for m in messages if not (arm=='legacy' and m.get('role')=='user'
        and str(m.get('content','')).startswith(study.subagent.ROUND_MARKER))]


def sources():
    result=probe.imported_sources()
    result[str(Path(__file__).resolve().relative_to(ROOT))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


def freeze(out):
    _,settings=study.route()
    cases=[c for c in study.read(study.FIXTURE)['cases'] if c['kind']!='chat']
    order=[c['id'] for c in cases];random.Random(20261031).shuffle(order)
    assignments={}
    for kind in ('investigation','reading','analysis'):
        ids=[c['id'] for c in cases if c['kind']==kind]
        for i,ident in enumerate(ids):assignments[ident]=list(ARMS[::(-1 if i%2 else 1)])
    manifest={'experiment':'D2g_worker_round_state','cases':cases,'settings':settings,'persona':study.persona(),
        'source_hashes':sources(),'order':order,'max_attempts':288,
        'assignments':assignments,
        'gate':{'completion_minimum':.9,'strictly_more_completions':True,'budget_violations':0},
        'limits':study.LIMITS,'interpretation':'worker_protocol_only_not_autonomous_or_parent_quality'}
    manifest['freeze_sha256']=study.digest(manifest)
    out.mkdir(parents=True,exist_ok=False);os.chmod(out,0o700);(out/'results').mkdir()
    study.write(out/'freeze.json',manifest,exclusive=True)
    print(json.dumps({'workers':96,'max_attempts':288,'freeze_sha256':manifest['freeze_sha256']}),flush=True)


def validate(out):
    manifest=study.load_frozen(out)
    _,settings=study.route()
    if manifest['source_hashes']!=sources():raise ValueError('study_sources_changed')
    if manifest['settings']!=settings or manifest['persona']!=study.persona():raise ValueError('study_settings_changed')
    return manifest


async def run_task(case,arm,role,config):
    start=time.monotonic()
    budget=study.Budget(start+study.LIMITS['seconds'])
    messages,_,refs,_=study.prepare(case,role)
    calls=[]
    async def complete(messages,schemas,allowed,remaining,tokens):
        ticket=budget.reserve(min(tokens,config.max_output_tokens),child=True)
        if ticket is None:return study.native_chat.Turn(False,reason='attempt_budget')
        turn=None
        try:
            turn=await study.native_chat.complete(messages_for(messages,arm),schemas,allow_tools=allowed,
                config=replace(config,timeout=min(config.timeout,remaining),max_output_tokens=ticket.tokens))
            calls.append({'ok':turn.ok,'tools':[c['function']['name'] for c in turn.message.get('tool_calls',[])],
                          'usage_known':turn.diagnostics.get('usage_reported') is True})
            return turn
        finally:budget.settle(ticket,turn)
    def factory(task,names):
        owner=study.EvidenceSession(case['documents'])
        return study.subagent.ToolSession(owner.execute,lambda:True,context=study.sc.encode({
            'mode':'fixed_snapshot','sources':[{'title':d['title'],'url':f'https://fixture.invalid/{i}'}
                for i,d in enumerate(case['documents'],1)],'shared_records':[1]}))
    worker=study.subagent.Delegation(budget=budget,schemas=study.SCHEMAS,
        materials=study.sc.materials(messages,refs),factory=factory,complete=complete,available=lambda:True)
    budget.take_tool()
    raw=await worker.execute('delegate_task',{'task':case['current'],'context_refs':['current'],
        'tools':['web_search','read_url','read_evidence','read_shared_message']},45)
    value=study.sc.parse(raw)
    return {'status':value['status'],'reason':value['reason'],'preview':value,'calls':calls,
            'ledger':budget.snapshot(),'seconds':round(time.monotonic()-start,3)}


async def run(out):
    manifest=validate(out);config,_=study.route();study.model_usage.configure(None)
    lock=out/'running.lock'
    with lock.open('x') as stream:stream.write(str(os.getpid()))
    cases={c['id']:c for c in manifest['cases']}
    semaphore=asyncio.Semaphore(2)
    async def pair(ident):
        async with semaphore:
            for arm in manifest['assignments'][ident]:
                path=out/'results'/f'{ident}-{arm}.json'
                if path.exists():continue
                marker=path.with_suffix('.started')
                if marker.exists():
                    study.write(path,{'status':'interrupted','reason':'previously_started','ledger':None,
                                      'seconds':None,'calls':[]},exclusive=True)
                    continue
                study.write(marker,{'freeze_sha256':manifest['freeze_sha256']},exclusive=True)
                result=await run_task(cases[ident],arm,manifest['persona'],config)
                study.write(path,result,exclusive=True)
            print(json.dumps({'workers_finished':len(list((out/'results').glob('*.json'))),'total':96}),flush=True)
    try:
        await asyncio.gather(*(pair(ident) for ident in manifest['order']))
        audit={'freeze_sha256':manifest['freeze_sha256'],'sources_match':sources()==manifest['source_hashes']}
        study.write(out/'source-audit.json',audit)
        if not audit['sources_match']:raise ValueError('study_sources_changed')
    finally:lock.unlink(missing_ok=True)


def summarize(out):
    manifest=study.load_frozen(out);arms={}
    for arm in ARMS:
        rows=[study.read(out/'results'/f'{c["id"]}-{arm}.json') for c in manifest['cases']]
        known=[r for r in rows if r['ledger'] is not None]
        arms[arm]={'outcomes':dict(study.Counter(r['status'] for r in rows)),
            'reasons':dict(study.Counter(r['reason'] for r in rows)),
            'completed':sum(r['status']=='completed' for r in rows),
            'attempts':sum(r['ledger']['model_attempts'] for r in known),
            'seconds_p95':study.percentile([r['seconds'] for r in known],.95),
            'violations':len(rows)-len(known)+sum(r['ledger']['model_attempts']>3 or r['ledger']['child_output_tokens']>6144
                or r['ledger']['reserved_tokens']!=0 or r['seconds']>46 for r in known)}
    audit=study.read(out/'source-audit.json')
    matched=audit.get('sources_match') is True and audit.get('freeze_sha256')==manifest['freeze_sha256'] and sources()==manifest['source_hashes']
    passed=matched and arms['round_state']['completed']>=.9*48 and arms['round_state']['completed']>arms['legacy']['completed'] and all(a['violations']==0 for a in arms.values())
    report={'arms':arms,'sources_match':matched,'protocol_gate':passed,'d3_eligible':False,
            'quality_evaluated':False,'autonomous_selection_evaluated':False}
    study.write(out/'summary.json',report);print(json.dumps(report),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['freeze','run','summarize'])
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.action=='run':
        if not args.live:parser.error('run requires --live')
        asyncio.run(run(args.output))
    else:globals()[args.action](args.output)
