import ast,asyncio,json,pathlib,sys,time,subprocess,tempfile
from dataclasses import replace
BASE=pathlib.Path(__file__).resolve().parents[3]
if '--live' not in sys.argv:
 raise SystemExit('Explicit --live required: runs fixed invented cases against the configured official provider.')
sys.path.insert(0,str(BASE))
from qq_hermes_bridge import config_utils,model_routing,model_client,reply_compression,model_output,native_chat,answer_agent,transcript_prompt
OUTPUT=pathlib.Path(tempfile.mkdtemp(prefix='qq-hermes-reply-focus-'))
config_utils.load_dotenv(BASE/'.env')
cfg=model_routing.load_model_routing_config()
config=model_client.OpenAICompatibleTextConfig(cfg.direct_base_url or cfg.primary_base_url,cfg.direct_fast_model_alias or cfg.primary_model,cfg.direct_api_key_env or cfg.primary_api_key_env,8,max_output_tokens=cfg.direct_max_output_tokens,reasoning_effort='off')
assert native_chat.is_official_deepseek_endpoint(config.base_url)
def policy(file,name):
 src=subprocess.run(['git','show','e8f24e11338bb6a7aca8c87aadb523b632f635d1:qq_hermes_bridge/'+file],cwd=BASE,capture_output=True,text=True,check=True).stdout
 return next(ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
code='```python\nROWS = [\n'+''.join(f'    ({i}, {i+1}),\n' for i in range(90))+']\nprint(sum(a*b for a,b in ROWS))\n```\n必须先确认数据齐全，不能把缺失记录视为零。'
cases=[
 {'name':'reaction','question':'这键盘才八十块啊哈哈','draft':'是啊，八十块确实挺便宜。\n\n买键盘还要看轴体、键帽、热插拔、无线延迟和售后。下面分机械键盘、薄膜键盘和静电容键盘展开各自优缺点。\n\n如果打游戏最好关注回报率，办公则优先声音。总之，便宜归便宜，还得全面权衡。你主要打游戏还是办公？','required':['八十'],'forbidden':['轴体','售后','回报率','办公']},
 {'name':'excluded_recommendations','question':'只要独立游戏，晨星和雾港都玩过了，推荐别的。','draft':'先按类型分：晨星适合解谜，雾港适合探索。独立游戏还有动作、叙事和经营多个赛道。\n\n可以试试虚构的《纸月》：手绘解谜，人物嘴硬心软，符合你要的反差。另一个是虚构的《石灯》：短篇探索，节奏安静。\n\n若是书籍或电影，也可以考虑其他媒介。你到底喜欢哪一类？','required':['纸月','石灯'],'forbidden':['晨星','雾港','电影','到底']},
 {'name':'calculation','question':'按这份虚构账单，合计多少钱？','draft':'合计 360 元：配件 120 元，加上主体 240 元。这是假定账单不另加运费和税费。\n\n这个产品有甲乙丙三种结构，不同材料寿命不同。如果平时使用频繁，最好长期关注替换配件的价格与市场动态。总之，合计是 360 元。','required':['360','120','240','运费','税费'],'forbidden':['寿命','市场动态']},
 {'name':'necessary_code','question':'原样提供完整可运行的程序，包括全部90条数据及最后的缺失处理条件，不省略数据。','draft':code,'exact':True},
 {'name':'conditional','question':'按虚构设备规则，什么条件下可以打开？','draft':'只有断电且温度低于 35℃ 才能打开 A 型；B 型不能套用此规则。不知道温度就先测量。\n\n设备制造的历史经历很多阶段，设计理念也非常丰富。今天我们从科学哲学谈起。','required':['断电','35','A','B','测量'],'forbidden':['哲学','制造的历史']},
 {'name':'ambiguous_followup','question':'为什么不行？','draft':'这次不能执行，是因为记录标明设备尚未断电；只有断电且温度低于 35℃ 才能打开。温度现在也没确认，不能把未知当成满足条件。','required':['断电','35','没确认'],'forbidden':[]},
]
generation=[
 {'name':'followup_exclusion','history':[{'role':'user','content':'甲：想要独立游戏，喜欢嘴硬心软的角色。'},{'role':'assistant','content':'此前推荐了虚构的晨星、雾港。'},{'role':'user','content':'乙：我想知道咖啡机多少钱。'},{'role':'user','content':'可用资料：纸月、石灯都是独立游戏；纸月是手绘解谜，主角嘴硬心软；石灯是短篇探索。这里的作品全部虚构。'}],'question':'甲：只要独立游戏，晨星和雾港都玩过了，换个没推荐过的。','required':['纸月'],'forbidden':['咖啡','推荐晨星','推荐雾港']},
 {'name':'reaction_no_old_topic','history':[{'role':'user','content':'乙：上周聊的咖啡机已经买了。'},{'role':'assistant','content':'咖啡机保养需要清洗，下面分很多步骤讨论。'},{'role':'user','content':'甲：刚看到这键盘只卖八十块。'}],'question':'甲：这价格还挺惊喜的哈哈','required':[],'forbidden':['咖啡','清洗','保养','步骤']},
 {'name':'quoted_target','history':[{'role':'user','content':'乙：今天要买咖啡机，之前问过清洗。'},{'role':'user','content':'甲引用的报价：主体240元，配件120元，不含运费和税费。'}],'question':'甲：这个合计多少钱？按引用的报价算。','required':['360'],'forbidden':['咖啡','清洗']},
 {'name':'required_explanation','history':[{'role':'user','content':'虚构规则：方案A一次性花费90元、每月20元；方案B无一次性费用、每月35元。不计利息，两方案服务相同。'}],'question':'完整算出两方案的成本交点，解释交点前后选哪个更便宜，写出公式和条件。','required':['90','20','35','6','A','B'],'forbidden':[]},
]
def check(text,case):
 return (text==case['draft']) if case.get('exact') else all(k in text for k in case.get('required',[])) and not any(k in text for k in case.get('forbidden',[]))
async def main():
 report=[]
 for idx,case in enumerate(cases):
  for mode in (['baseline','focus'] if idx%2==0 else ['focus','baseline']):
   async def complete(messages,tools,**kwargs):
    if mode=='baseline':messages=[{'role':'system','content':policy('reply_compression.py','POLICY')},{'role':'user','content':json.dumps({'question':case['question'],'draft':case['draft']},ensure_ascii=False)}]
    turn=await native_chat.complete(messages,tools,**kwargs)
    if mode=='baseline' and turn.ok and type(turn.message.get('content')) is str:
     turn=replace(turn,message={**turn.message,'content':json.dumps({'focus':'Baseline parser compatibility','reply':turn.message['content']},ensure_ascii=False)})
    return turn
   started=time.monotonic()
   result=await reply_compression.compress(case['question'],case['draft'],config=config,accept=model_output.output_safe_when_guard_unavailable,complete=complete)
   row={'stage':'editor','case':case['name'],'mode':mode,'duration_s':round(time.monotonic()-started,3),'input_chars':len(case['draft']),'output_chars':len(result.text),'outcome':result.outcome,'checks_passed':check(result.text,case),'tokens':result.output_tokens}
   report.append(row);print(json.dumps(row),flush=True)
   (OUTPUT/(case['name']+'-'+mode+'.txt')).write_text(result.text)
 for idx,case in enumerate(generation):
  for mode in (['baseline','focus'] if idx%2==0 else ['focus','baseline']):
   meta={'role':'user','content':'本轮可选图片编号：[]\n当前问题中的公开链接：无\n'+('最终正文按需展开，保留关键结论、必要条件和理由。' if mode=='baseline' else '最终正文先答当前这一问，再补必要条件和依据；只展开满足当前需求所需的内容。')+'\n尚未调用本轮检索工具，不声称已经核实。按需调用并最终回答。'}
   current={'role':'user','content':'【刚收到的消息（本次只回答这一条）】\n'+case['question']}
   system=([{'role':'system','content':policy('answer_agent.py','POLICY')},{'role':'system','content':transcript_prompt.SYSTEM}] if mode=='baseline' else [{'role':'system','content':transcript_prompt.SYSTEM+'\n\n【本轮回答要求】\n'+answer_agent.POLICY}])
   messages=system+case['history']+([current,meta] if mode=='baseline' else [meta,current])
   started=time.monotonic();result=await native_chat.complete(messages,[],config=replace(config,timeout=30,reasoning_effort=cfg.direct_reasoning_effort),allow_tools=False)
   txt=result.message.get('content','') if result.ok else ''
   row={'stage':'generation','case':case['name'],'mode':mode,'duration_s':round(time.monotonic()-started,3),'output_chars':len(txt),'checks_passed':bool(txt) and not result.truncated and check(txt,case),'tokens':result.output_tokens,'ok':result.ok}
   report.append(row);print(json.dumps(row),flush=True)
   (OUTPUT/('gen-'+case['name']+'-'+mode+'.txt')).write_text(txt)
 (OUTPUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')

async def finish_generated_drafts():
 report=[]
 gen=json.loads((OUTPUT/'report.json').read_text())
 for case in generation:
  for mode in ['baseline','focus']:
   draft=(OUTPUT/('gen-'+case['name']+'-'+mode+'.txt')).read_text()
   async def complete(messages,tools,**kwargs):
    if mode=='baseline':messages=[{'role':'system','content':policy('reply_compression.py','POLICY')},{'role':'user','content':json.dumps({'question':case['question'],'draft':draft},ensure_ascii=False)}]
    turn=await native_chat.complete(messages,tools,**kwargs)
    if mode=='baseline' and turn.ok and type(turn.message.get('content')) is str:
     turn=replace(turn,message={**turn.message,'content':json.dumps({'focus':'Baseline parser compatibility','reply':turn.message['content']},ensure_ascii=False)})
    return turn
   start=time.monotonic();r=await reply_compression.compress(case['question'],draft,config=config,accept=model_output.output_safe_when_guard_unavailable,complete=complete)
   d=round(time.monotonic()-start,3)
   g=next(x for x in gen if x['stage']=='generation' and x['case']==case['name'] and x['mode']==mode)
   passed=check(r.text,case)
   if case['name']=='reaction_no_old_topic':passed=passed and not any(w in r.text for w in ['退','买之前','冲突','三模','薄膜','售后'])
   row={'case':case['name'],'mode':mode,'editor_seconds':d,'paired_total_seconds':round(g['duration_s']+d,3),'output_chars':len(r.text),'checks_passed':passed,'outcome':r.outcome}
   print(json.dumps(row),flush=True);report.append(row)
   (OUTPUT/('final-'+case['name']+'-'+mode+'.txt')).write_text(r.text)
 (OUTPUT/'final-report.json').write_text(json.dumps(report,indent=2)+'\n')

async def evaluate():
 await main()
 await finish_generated_drafts()
asyncio.run(evaluate())
