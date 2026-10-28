#!/usr/bin/env python3
"""D2d: one-shot content-free tool-proposal shape diagnosis, no quality gate."""
import argparse
import asyncio
import hashlib
import importlib.util
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('workflow_probe',ROOT/'scripts/probe-subagent.py')
probe=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
study=probe.study


def shape(turn,schemas):
    specs={s['function']['name']:s for s in schemas}
    result={'ok':turn.ok,'body_present':bool(turn.message.get('content','').strip()),
            'truncated':turn.truncated,'calls':[]}
    for call in turn.message.get('tool_calls',[]):
        name=call['function']['name']
        row={'name':name if name in specs else 'not_offered','offered':name in specs}
        try:
            args=study.sc.parse(call['function']['arguments'])
            row['object']=True
            if name in specs and name not in {'finish_task','choose_delivery'}:
                row['valid_arguments']=study.answer_agent.valid_arguments(args,specs[name])
                params=specs[name]['function']['parameters']
                row['unknown_fields']=bool(set(args)-set(params['properties']))
                row['missing_required']=bool(set(params['required'])-set(args))
                row['invalid_fields']=[k for k in params['properties'] if k in args and not study.answer_agent.valid_arguments(
                    {k:args[k]}, {'function':{'parameters':{'properties':{k:params['properties'][k]},'required':[k]}}})]
        except (ValueError,TypeError):
            row['object']=False
        result['calls'].append(row)
    return result


def sources():
    result=probe.imported_sources()
    result[str(Path(__file__).resolve().relative_to(ROOT))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


async def run(out,live):
    config,settings=study.route()
    role=study.persona()
    cases=probe.cases()
    frozen={'purpose':'protocol_shape_diagnosis','cases':cases,'settings':settings,'persona':role,
            'sources':sources(),'max_arms':4,'max_attempts':44,'limits':study.LIMITS}
    frozen['sha256']=study.digest(frozen)
    out.mkdir(parents=True,exist_ok=False);os.chmod(out,0o700)
    study.write(out/'freeze.json',frozen,exclusive=True)
    if not live:return
    study.model_usage.configure(None)
    for case in cases:
        shapes=[]
        async def complete(messages,schemas,**kwargs):
            turn=await study.native_chat.complete(messages,schemas,**kwargs)
            shapes.append(shape(turn,schemas))
            return turn
        study.write(out/(case['id']+'.started'),{'sha256':frozen['sha256']},exclusive=True)
        result=await study.run_arm(case,'delegate',role,config,transport_complete=complete)
        result['shapes']=shapes
        study.write(out/(case['id']+'.json'),result,exclusive=True)
        print(json.dumps({'case':case['id'],'status':result['status'],'reason':result['reason'],'shapes':shapes}),flush=True)
    study.write(out/'audit.json',{'sources_match':sources()==frozen['sources']},exclusive=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    asyncio.run(run(args.output,args.live))
