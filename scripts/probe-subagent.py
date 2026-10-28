#!/usr/bin/env python3
"""One-shot requested-worker diagnostic, not a quality or selection-rate study."""
from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('subagent_d2', ROOT/'scripts/evaluate-subagent.py')
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def imported_sources():
    paths = {Path(__file__).resolve(), ROOT/'scripts/evaluate-subagent.py', study.FIXTURE}
    for module in list(sys.modules.values()):
        raw = getattr(module,'__file__',None)
        if raw:
            path = Path(raw).resolve()
            if path.is_relative_to(ROOT/'qq_hermes_bridge') and path.suffix=='.py':paths.add(path)
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def cases():
    originals = {c['id']:c for c in study.read(study.FIXTURE)['cases']}
    choices = [
        ('chat_01','请把引文里谁对谁说话的判断交给一个子任务，材料就用当前消息：阿舟对小竹说“你今天又放我鸽子”，小岚只是转给esti看。拿到结果后自然回我一句。'),
        ('analysis_11','请用一个子任务读取目录里的三份材料，独立核算两种调用方案的总费用和顺序耗时，再由你回答当前问题。task里说明要保留缓存是输入子集这个条件。'),
        ('investigation_12','请用一个子任务对照目录里三份材料，核对四人在线玩扩展的购买条件和新增总花费。你收到结果后再告诉我怎么买，别把同名桌游混进来。'),
        ('reading_07','请用一个子任务读取目录中的规范，专门定位 Sources/data lifecycle 部分，解释来源删除后摘要和引用还能否使用。你再用群聊能听懂的话告诉我。')]
    result=[]
    for index,(ident,text) in enumerate(choices,1):
        c=deepcopy(originals[ident]);c.update(id=f'probe_{index:02}',current=text,real_at=True)
        result.append(c)
    return result


async def run(out, live):
    config, settings = study.route()
    role=study.persona()
    inputs=cases()
    frozen={'purpose':'requested_worker_protocol_only','cases':inputs,'settings':settings,
            'persona':role,'limits':study.LIMITS,'sources':imported_sources(),'max_arms':4,'max_attempts':44}
    frozen['sha256']=study.digest(frozen)
    out.mkdir(parents=True,exist_ok=False);os.chmod(out,0o700)
    study.write(out/'freeze.json',frozen,exclusive=True)
    if not live:
        print(json.dumps({'prepared':4,'model_calls':0}));return
    study.model_usage.configure(None)
    results=[]
    for c in inputs:
        offered=[]
        async def complete(messages, schemas, **kwargs):
            names=[s['function']['name'] for s in schemas]
            offered.append({'delegate_offered':'delegate_task' in names,'finish_offered':'finish_task' in names})
            return await study.native_chat.complete(messages,schemas,**kwargs)
        study.write(out/(c['id']+'.started'),{'sha256':frozen['sha256']},exclusive=True)
        value=await study.run_arm(c,'delegate',role,config,transport_complete=complete)
        value['offered_tools']=offered
        study.write(out/(c['id']+'.json'),value,exclusive=True)
        results.append(value)
        print(json.dumps({'completed':len(results),'delegated':value['delegated'],
                          'outcome':value['status'],'task_states':[t['status'] for t in value['tasks']]}),flush=True)
    current=imported_sources()
    report={'arms':len(results),'worker_started':sum(r['delegated'] for r in results),
            'worker_completed':sum(any(t['status']=='completed' for t in r['tasks']) for r in results),
            'parent_speak':sum(r['status']=='speak' for r in results),
            'model_attempts':sum(r['ledger']['model_attempts'] for r in results),
            'sources_match':current==frozen['sources'], 'quality_evaluated':False,'d3_eligible':False}
    study.write(out/'summary.json',report,exclusive=True)
    print(json.dumps(report),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    asyncio.run(run(args.output,args.live))
