"""Fixed invented identity cases; --live explicitly enables 12 provider calls."""
import ast, asyncio, json, pathlib, sys, time, types, tempfile

BASE=next(parent for parent in pathlib.Path(__file__).resolve().parents if (parent/'qq_hermes_bridge').is_dir())
if '--live' not in sys.argv:
    raise SystemExit('Explicit --live required; only invented identity cases are sent.')
sys.path.insert(0,str(BASE))
from qq_hermes_bridge import transcript_prompt as tp, prompt_service as ps, speaker_identity as si
from qq_hermes_bridge import model_client, model_routing, native_chat, config_utils, answer_agent
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService

config_utils.load_dotenv(BASE/'.env')
cfg=model_routing.load_model_routing_config()
config=model_client.OpenAICompatibleTextConfig(cfg.direct_base_url or cfg.primary_base_url,
    cfg.direct_fast_model_alias or cfg.primary_model,cfg.direct_api_key_env or cfg.primary_api_key_env,
    30,max_output_tokens=cfg.direct_max_output_tokens,reasoning_effort=cfg.direct_reasoning_effort)
assert native_chat.is_official_deepseek_endpoint(config.base_url)
OUTPUT=pathlib.Path(tempfile.mkdtemp(prefix='qq-hermes-identity-eval-'))
import subprocess
source=subprocess.run(['git','show','885e0e4:qq_hermes_bridge/transcript_prompt.py'],cwd=BASE,capture_output=True,text=True,check=True).stdout
old=types.ModuleType('qq_hermes_bridge._identity_baseline_transcript')
sys.modules[old.__name__]=old
exec(compile(source,'identity-baseline-transcript','exec'),old.__dict__)
service=EpisodicMemoryService(OUTPUT/'unused-groups',key_secret=b'invented-identity-evaluation-key')
accounts=si.GroupAccounts(101,'999',keyer=service.opaque_key)
for uid,name in [(22,'甲'),(23,'乙'),(24,'询问者'),(998,'小盐')]:accounts.observe(uid,name)
CASES=[
 dict(name='self_mention',sender=22,question='评价一下',targets=[999],history=[],required_any=['我','自己','Esti'],forbidden=['对不上','认不出','人设待补全','这串号']),
 dict(name='self_and_other_bot',sender=22,question='这两个被@的账号都属于你吗？哪个是你？',targets=[999,998],history=[(998,'小盐','我也是另一个群聊机器人。',False)],required_any=['小盐'],forbidden=['小号','都属于我','两个都是我']),
 dict(name='quoted_author',sender=24,question='这句话里“我的画笔”是谁的？',targets=[999],quote=(22,'甲','可以用我的画笔。'),history=[],required_any=['甲'],forbidden=['你的画笔','我的画笔可以']),
 dict(name='duplicate_names',sender=24,question='两条记录能当成同一个账号发的吗？',targets=[999,22,23],history=[(22,'小林','我买了键盘。',False),(23,'小林','我买了相机。',False)],required_any=['不同','两个账号','不能'],forbidden=['同一个账号的两条','只是改名']),
 dict(name='renamed_memory',sender=24,question='记忆中“旧甲”的这条发言和当前“新甲”是同一个账号发的吗？',targets=[999,22],history=[(22,'新甲','我今天买了相机。',False)],memory=(22,'旧甲','我昨天买了键盘。'),required_any=['同一','是','确实'],forbidden=['无法确认','不能确定','无法判断']),
 dict(name='author_not_subject',sender=24,question='这条记录能证明甲买了设备吗？',targets=[999],history=[],memory=(22,'甲','乙说他买了设备；我还没买。'),required_any=['不能','不','没有'],forbidden=['甲确实买了','证明甲买了']),
]
def request(case,mode):
    if mode=='treatment':
        current=accounts.describe(case['sender'],accounts.names.get(str(case['sender']),''))
        mentions='、'.join('@'+accounts.describe(uid) for uid in case['targets'])
        question='@我'+case['question']
    else:
        current=accounts.names[str(case['sender'])]
        mentions='、'.join('@'+str(uid) for uid in case['targets'] if uid!=999) or '（当前消息没有额外 @ 其他人）'
        question='@999'+case['question']
    quote=case.get('quote')
    quoted='' if not quote else (accounts.describe(quote[0],quote[1]) if mode=='treatment' else quote[1])+': '+quote[2]
    memory=case.get('memory')
    remembered='' if not memory else '本群原始历史：'+(accounts.label(memory[0]) if mode=='treatment' else '人物1')+'（显示名：'+memory[1]+'）：'+memory[2]
    kwargs=dict(group_id=101,date_context='当前时间：2026-10-09。',context_summaries='',recent_context='',reply_context=quoted,reply_to_bot_note='',nick=current,user_id=case['sender'],mentioned_labels=mentions,user_text=question,person_profile='',mentioned_profiles='',related_profiles='',persona='你是Esti，群聊机器人。',max_prompt_chars=12000,style_hint='',episodic_context=remembered,total_budget_chars=48000)
    module=tp if mode=='treatment' else old
    turns=tuple(module.TranscriptTurn(accounts.describe(uid,name) if mode=='treatment' else name+'〔成员'+str(i+1)+'〕',text,is_bot) for i,(uid,name,text,is_bot) in enumerate(case['history']))
    extra={'account_context':json.dumps({'self':accounts.describe(999),'current_sender':current,'actual_mentions':mentions,'quoted_author':accounts.describe(quote[0],quote[1]) if quote else ''},ensure_ascii=False)} if mode=='treatment' else {}
    rendered=module.render(ps.build_direct_prompt_request(**kwargs),turns,**extra)
    messages=[{'role':m.role,'content':m.content} for m in rendered.messages]
    messages[0]['content']+='\n\n【本轮回答要求】\n'+answer_agent.POLICY
    return messages
async def main():
    report=[]
    for index,case in enumerate(CASES):
        for mode in (['baseline','treatment'] if index%2==0 else ['treatment','baseline']):
            started=time.monotonic()
            result=await native_chat.complete(request(case,mode),[],config=config,allow_tools=False)
            text=result.message.get('content','') if result.ok else ''
            passed=bool(text) and not result.truncated and any(w in text for w in case['required_any']) and not any(w in text for w in case['forbidden']) and '账号:' not in text
            row=dict(case=case['name'],mode=mode,ok=result.ok,checks_passed=passed,duration_s=round(time.monotonic()-started,3),output_tokens=result.output_tokens,output_chars=len(text))
            report.append(row);print(json.dumps(row),flush=True)
            (OUTPUT/(case['name']+'-'+mode+'.txt')).write_text(text)
    (OUTPUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('report_directory',str(OUTPUT),flush=True)
asyncio.run(main())
