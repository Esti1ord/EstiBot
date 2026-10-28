#!/usr/bin/env python3
"""D2b: direct / original description / one clarified description. Offline only."""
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
import sys

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('subagent_probe',ROOT/'scripts/probe-subagent.py')
probe=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
study=probe.study

DESCRIPTION=(
    '把边界清楚、能独立交付的材料阅读、来源核对或计算分析交给一个内部工作者。'
    '它与主会话使用相同模型，在独立上下文中读取你选择的资料工具；'
    '可以在你自己读取全文前委派，使长原文和中间核对留在子会话，返回结论和可展开证据。'
    'task 写具体目标、范围、必要条件和交付内容，并交代可读的链接或转发目录；'
    'context_refs 选 current 或已有 sN 原文，tools 只选本轮可用的资料工具，纯分析可为空。'
    '它看不到未传入的群聊，也不能沿用你已读取来源的数字编号。'
    '普通接话、一次查询或现有材料足以完成时可自己处理；委派会增加模型调用与顺序等待，不保证更快或更准。'
    '本轮最多一个子任务且父子共用总预算。你仍负责群聊判断、核对成果与最终回答，不让子任务代替参与决定。')
ARMS=('direct','legacy','delegate')


def sources():
    result=probe.imported_sources()
    result[str(Path(__file__).resolve().relative_to(ROOT))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


def offered(schemas,arm):
    copied=deepcopy(schemas)
    if arm=='delegate':
        for schema in copied:
            if schema['function']['name']=='delegate_task':schema['function']['description']=DESCRIPTION
    return copied


def freeze(out):
    config,settings=study.route()
    cases=study.read(study.FIXTURE)['cases'];study.validate_cases(cases)
    rng=random.Random(20261029)
    assignments={}
    for kind in ('investigation','reading','analysis','chat'):
        ids=[c['id'] for c in cases if c['kind']==kind];rng.shuffle(ids)
        flags=[i%2 for i in range(len(ids))];rng.shuffle(flags)
        for i,ident in enumerate(ids):
            sequence=list(ARMS[i%3:]+ARMS[:i%3])
            assignments[ident]={'execution':sequence,'display':list(study.ARMS[::-1] if flags[i] else study.ARMS)}
    order=[c['id'] for c in cases];rng.shuffle(order)
    manifest={'version':1,'experiment':'D2b_description','cases':cases,'settings':settings,'persona':study.persona(),
        'limits':study.LIMITS,'gates':study.GATES,'source_hashes':sources(),'assignments':assignments,'order':order,
        'descriptions':{'legacy':study.subagent.TOOLS[0]['function']['description'],'delegate':DESCRIPTION},
        'max_provider_attempts':72*3*11,'quality_labels':'human_only','dataset_status':'reused_fixed_challenge_not_unseen'}
    manifest['freeze_sha256']=study.digest(manifest)
    out.mkdir(parents=True,exist_ok=False);os.chmod(out,0o700);(out/'results').mkdir()
    study.write(out/'freeze.json',manifest,exclusive=True)
    print(json.dumps({'cases':72,'arms':216,'live_calls':0,'freeze_sha256':manifest['freeze_sha256']}))


def validate(out):
    m=study.load_frozen(out)
    if m.get('experiment')!='D2b_description' or m['source_hashes']!=sources():raise ValueError('study_sources_changed')
    _,settings=study.route()
    if m['settings']!=settings or m['persona']!=study.persona():raise ValueError('study_settings_changed')
    return m


async def run(out):
    manifest=validate(out);config,_=study.route();study.model_usage.configure(None)
    lock=out/'running.lock'
    with lock.open('x') as stream:stream.write(str(os.getpid()))
    cases={c['id']:c for c in manifest['cases']}
    semaphore=asyncio.Semaphore(2)
    async def pair(ident):
        async with semaphore:
            for arm in manifest['assignments'][ident]['execution']:
                path=out/'results'/f'{ident}-{arm}.json'
                if path.exists():continue
                marker=path.with_suffix('.started')
                if marker.exists():
                    study.write(path,{'status':'interrupted','reply':'','reason':'attempt_previously_started',
                        'seconds':None,'ledger':None,'calls':[],'tasks':[],'delegated':None},exclusive=True)
                    continue
                study.write(marker,{'freeze_sha256':manifest['freeze_sha256']},exclusive=True)
                schema_turns=[]
                async def complete(messages,schemas,**kwargs):
                    prepared=offered(schemas,arm)
                    schema_turns.append({'delegate_offered':any(s['function']['name']=='delegate_task' for s in prepared),
                                         'schema_sha256':study.digest(prepared)})
                    return await study.native_chat.complete(messages,prepared,**kwargs)
                result=await study.run_arm(cases[ident],'direct' if arm=='direct' else 'delegate',
                    manifest['persona'],config,transport_complete=complete)
                result['schema_turns']=schema_turns
                study.write(path,result,exclusive=True)
            print(json.dumps({'completed_arms':len(list((out/'results').glob('*.json'))),'total_arms':216}),flush=True)
    try:
        await asyncio.gather(*(pair(ident) for ident in manifest['order']))
        audit={'freeze_sha256':manifest['freeze_sha256'],'sources_match':sources()==manifest['source_hashes']}
        study.write(out/'source-audit.json',audit)
        if not audit['sources_match']:raise ValueError('study_sources_changed')
    finally:lock.unlink(missing_ok=True)


def summarize(out):
    # Reuse score validation without changing the source collector of the running study.
    # The original scorer reports its broader collector; separately preserve both facts.
    study.summarize(out)
    report=study.read(out/'summary.json');manifest=study.load_frozen(out)
    report['original_collector_matches']=report['current_sources_match_freeze']
    report['current_sources_match_freeze']=sources()==manifest['source_hashes']
    audit=study.read(out/'source-audit.json') if (out/'source-audit.json').exists() else {}
    report['run_end_sources_match']=audit.get('sources_match') is True and audit.get('freeze_sha256')==manifest['freeze_sha256']
    rows=[study.read(out/'results'/f'{c["id"]}-legacy.json') for c in manifest['cases']]
    report['legacy_diagnostic']={'actual_delegation':sum(r.get('delegated') is True for r in rows),
        'worker_completed':sum(any(t['status']=='completed' for t in r.get('tasks',[])) for r in rows),
        'outcomes':dict(study.Counter(r['status'] for r in rows))}
    report['candidate_worker_completed']=sum(any(t['status']=='completed' for t in study.read(
        out/'results'/f'{c["id"]}-delegate.json').get('tasks',[])) for c in manifest['cases'])
    # Reporting does not promote D3. Human/resource adjudication is separate.
    report['automatic_gate_candidate']=False
    study.write(out/'summary.json',report)
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['freeze','run','export','summarize'])
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    if args.action=='run':
        if not args.live:parser.error('run requires --live')
        asyncio.run(run(args.output))
    elif args.action=='export':study.export(args.output)
    else:globals()[args.action](args.output)
