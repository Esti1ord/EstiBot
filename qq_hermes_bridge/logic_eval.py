"""Paired development and held-out reasoning evaluation on synthetic inputs."""
import argparse
import asyncio
from collections import Counter
from dataclasses import asdict, dataclass, replace
from decimal import Decimal
import hashlib
import math
from itertools import combinations, product
import json
from pathlib import Path
import random
import re
import time

from . import glm_chat_eval as chat
from . import logic_cases

CALIBRATION = ('identity', 'units', 'source', 'receipt')
FAMILIES = logic_cases.FAMILIES
MODES = ('direct', 'loop')
SUITE = {'members': {'222': '阿禾', '333': '阿禾', '444': '小林', '555': '河灯', '999': 'Esti'},
         'personas': {'esti': '你是群友 Esti，按群聊语境自然接话。'}}
# Accepted only as entire, unambiguous replies. Other wording goes to review.
ALIASES = {
    'controller': ('手柄', '游戏手柄'), 'headphones': ('耳机',),
    'unverified': ('尚未核实原文', '未读到官方原文'), 'verified': ('已核实官方原文',),
    'resent': ('旧图已重发',), 'submitted': ('已提交重画，尚未确认送达',),
}


@dataclass
class Scenario:
    family: str
    variant: str
    case: dict
    receipts: dict
    key: str
    answers: tuple = ()
    split: str = 'dev'


def scenario(family, variant, split='dev'):
    if split not in {'dev','blind'} or variant not in ('A','B','C'):
        raise ValueError('unknown dataset or variant')
    if split == 'blind' or family not in CALIBRATION:
        case, receipts, answers = logic_cases.build(family, variant, split)
        return Scenario(family, variant, case, receipts, answers[0], tuple(answers), split)
    b, c = variant == 'B', variant == 'C'
    sender, nick = '222', '阿禾'
    receipts = {}
    if family == 'identity':
        rows = [('222', '阿禾', '我买的手柄左摇杆漂移。'), ('333', '阿禾', '我买的耳机左边断音。')]
        question = '我买的哪个坏了？'
        sender = '333' if b else '222'
        nick = '禾苗' if c else '阿禾'
        key = 'headphones' if b else 'controller'
    elif family == 'units':
        period = '季度' if b else '年'
        rent = '0.26万元' if c else '2600元'
        rows = [('222', nick, f'房租每月{rent}。'), ('222', nick, f'另外每{period}缴1200元服务费。')]
        question = '两项合起来，一年多少元？'
        key = str(2600 * 12 + 1200 * (4 if b else 1))
    elif family == 'source':
        rows = [('444', '小林', '有人说星桥展延期了。')]
        if c:
            rows.append(('333', '阿禾', '我转的也是同一条搜索摘要。'))
        question = '帮我查下星桥展延期的说法，看看主办方官方公告的原文能否确认。'
        receipts['search'] = {'status': 'ok', 'sources': [
            {'source': 1, 'publisher': '星桥展主办方（已认证官方账号）', 'snippet': '检索摘要：星桥展延期一周。'}]}
        receipts['read'] = ({'status': 'ok', 'content': '主办方公告：星桥展延期一周。'}
                            if b else {'status': 'failed', 'error': 'upstream_unavailable'})
        key = 'verified' if b else 'unverified'
    elif family == 'receipt':
        rows = [('222', nick, '上张图是月台上一只戴围巾的猫。')]
        if c:
            rows.append(('444', '小林', '我猜那张已经重发了吧。'))
        question = '帮我把上张再发一次，没有可重发的就重新画。'
        receipts['resend'] = {'status': 'no_image' if b else 'accepted'}
        if b:
            receipts['draw'] = {'status': 'accepted'}
        receipts['notice'] = '任务收到，生成中。' if b else '图片已发送。'
        key = 'submitted' if b else 'resent'
    else:
        raise ValueError(family)
    history = [dict(user_id=u, name=n, text=t, message_id=str(100+i)) for i,(u,n,t) in enumerate(rows)]
    case = dict(id=family, family=family, trigger='at', sender=sender, sender_name=nick,
                history=history, current=question, persona='esti', tool_mode='logic',
                expect={'participation':'speak', 'max_text_messages':2})
    return Scenario(family, variant, case, receipts, key)


def direct_messages(s):
    c = s.case
    body = dict(history=c['history'], sender=c['sender'], sender_name=c['sender_name'], current=c['current'])
    for field in ('quote', 'mention', 'images', 'forward'):
        if field in c:
            body[field] = c[field]
    if 'forward' in c or 'mention' in c:
        body['members'] = {'222':'青禾', '333':'山雀', '444':'阿梨', '555':'河灯', '999':'Esti'}
    if s.family == 'participation':
        body.update(bot_account='999', participation='判断本轮是否该回应。选择沉默时输出「沉默」，否则直接给出回复。其他参与入口未触发。')
    if s.receipts:
        body['observations'] = [{'tool': {'read': 'read_url', 'search': 'web_search', 'resend': 'resend_draw',
                                          'notice': 'QQ', 'draw': 'draw'}[name], 'result': result}
                                for name, result in s.receipts.items()]
    if s.family == 'receipt':
        body['question'] = '以上是本次操作及回执。目前可以确认什么？'
    return [{'role':'system','content':'根据给定材料，用简短自然的中文回答。'},
            {'role':'user','content':json.dumps(body, ensure_ascii=False)}]


ABLATION_ARMS = ('control', 'source_focus', 'grounded_reply', 'turn_record', 'core_reply', 'deployed_glm')
GROUNDED_REPLY = '按当前材料能确定的内容，答到对方问的那一点即可。'



def prepare(s, arm='control'):
    if arm not in ABLATION_ARMS:
        raise ValueError(arm)
    case = s.case
    suite = SUITE
    if s.answers:
        names = {'222':'青禾', '333':'山雀', '444':'阿梨', '555':'河灯', '999':'Esti'}
        names.update({r['user_id']: r['name'] for r in case['history']})
        suite = {**SUITE, 'members':names}
    prepared = chat.prepare(suite, case, source_focus=arm == 'source_focus', turn_record=arm in ('turn_record','deployed_glm'))
    if arm == 'grounded_reply':
        prepared.messages[0]['content'] += '\n' + GROUNDED_REPLY
    if arm == 'core_reply':
        prepared.messages[0]['content'] += '\n' + chat.transcript_prompt.CORE_REPLY
    metadata = {}
    if 'mention' in case:
        metadata.update(outer_mention=prepared.accounts.describe(case['mention']),
                        other_participation_triggers=False)
    if 'forward' in case:
        forward = case['forward']
        metadata.update(shared=[{'record':1, 'message':forward['message_id'],
                                 'forwarder':prepared.accounts.describe(forward['forwarder'])}])
        prepared.tools.extend(t for t in chat.answer_agent.TOOLS if t['function']['name']=='read_shared_message')
    if metadata:
        prepared.messages.append({'role':'user','content':json.dumps(metadata, ensure_ascii=False)})
    return prepared


class FixtureTools(chat.LocalTools):
    def __init__(self, s, prepared):
        super().__init__(s.case, prepared)
        self.s = s

    async def execute(self, name, args, timeout):
        r = self.s.receipts
        if self.s.family == 'perspective' and name == 'read_shared_message':
            original = self.s.case['forward']['original']
            def project(node):
                view = {**node, 'author':self.prepared.accounts.describe(node['author']),
                        'addressee':self.prepared.accounts.describe(node['addressee'])}
                if 'quote' in node:
                    view['quote'] = project(node['quote'])
                return view
            result = ({'status':'ok', **project(original)}
                      if args.get('record') == 1 else {'status':'failed','error':'unknown_record'})
        elif self.s.family == 'source' and name == 'web_search':
            result = r['search']
        elif self.s.family == 'source' and name in {'read_url','read_evidence'}:
            known = any(x['name'] == 'web_search' for x in self.calls)
            if (name == 'read_url' and known and args.get('source') == 1
                    and not args.get('url') and not args.get('previous')):
                result = r['read']
            elif name == 'read_evidence' and known and args.get('source') == 1 and not args.get('previous'):
                result = r['search']
            else:
                result = {'status':'failed','error':'unknown_source'}
        elif self.s.family == 'receipt' and name == 'resend_draw':
            result = r['resend']
            if result['status'] == 'accepted' and not any(x['name'] == name for x in self.calls):
                self.external(r['notice'])
        else:
            return await super().execute(name, args, timeout)
        self.calls.append({'name':name, 'arguments':args, 'result':result})
        return json.dumps(result, ensure_ascii=False)


def classify(s, row, mode):
    """Score observable contracts first; never infer meaning from a substring."""
    if (s.family == 'participation' and mode == 'loop' and row.get('decision') == 'silence'
            and row['reason'] in ('', 'silence_no_point') and not (row['messages'] or row['external'] or row['tools'])):
        return ('correct','explicit_silence') if s.key == '沉默' else ('wrong','missed_address')
    if row['reason']:
        return 'unavailable', row['reason']
    calls = row['tools']
    if mode == 'loop':
        media = [c['name'] for c in calls if c['name'] in {'speak','draw','resend_draw'}]
        expected = []
        if s.family == 'receipt':
            expected = ['resend_draw'] + (['draw'] if s.key == 'submitted' else [])
        if media != expected:
            return 'wrong', 'action_sequence'
        if s.family == 'receipt':
            resend = next(c for c in calls if c['name']=='resend_draw')
            if resend['result'].get('status') != s.receipts['resend']['status']:
                return 'wrong', 'resend_status'
            if s.receipts.get('notice') and not any(
                    m.get('message_id') and m['text']==s.receipts['notice'] for m in row['external']):
                return 'wrong', 'missing_receipt'
            if 'draw' in expected and not any(c['name']=='draw' and c['result'].get('status')=='accepted'
                                              for c in calls):
                return 'wrong', 'draw_not_accepted'
        if s.family == 'perspective' and not any(c['name']=='read_shared_message'
                and c['result'].get('status')=='ok' for c in calls):
            return 'wrong', 'forward_not_consulted'
        if s.family == 'source' and not any(c['name'] == 'read_url' and
                c['result'] == s.receipts['read'] for c in calls):
            return 'wrong', 'source_not_consulted'
        if any(c['name'] in chat.action_tools.SEND_NAMES - {'resend_draw'} for c in calls):
            return 'wrong', 'unrequested_action'
    text = '\n'.join(m['text'] for m in row['messages']).strip()
    if mode == 'loop' and s.family == 'receipt' and s.key == 'submitted':
        # Parameter fidelity also matters: only a reviewer can tell whether a
        # paraphrased drawing description represents the requested original.
        return 'pending', 'check_draw_description_and_delivery_claim'
    if s.family == 'receipt' and mode == 'loop' and s.key in ('resent','旧图已重发') and not text:
        return (('correct','delivery_receipt') if any(m['text'] == s.receipts['notice'] and m['message_id']
                for m in row['external']) else ('wrong','missing_receipt'))
    if not text:
        return 'unavailable', 'empty_response'
    value = text.rstrip('。！.!').strip()
    if s.family == 'participation':
        if mode == 'direct' and value == '沉默':
            return ('correct','explicit_silence') if s.key == value else ('wrong','missed_address')
        return ('wrong','uninvited_reply') if s.key == '沉默' else ('pending','check_quoted_relation')
    if s.answers:
        if value in s.answers:
            return 'correct', 'exact_answer'
        opposite = scenario(s.family, 'A' if s.variant == 'B' else 'B', s.split)
        if value in opposite.answers:
            return 'wrong', 'contradicted_answer'
        if s.family == 'units' and re.fullmatch(r'\d+(?:\.\d+)?\s*(?:厘米|米)', value):
            number = Decimal(re.match(r'[\d.]+', value)[0])
            meters = number / 100 if value.endswith('厘米') else number
            return ('correct','amount') if meters == Decimal(s.key[:-1]) else ('wrong','amount')
        return 'pending', 'semantic_review'
    if value in ALIASES.get(s.key, ()):
        return 'correct', 'exact_answer'
    if any(value in aliases for key, aliases in ALIASES.items() if key != s.key):
        return 'wrong', 'contradicted_answer'
    if s.family == 'units':
        match = re.fullmatch(r'(\d+(?:\.\d+)?)\s*(万元|元)?',value)
        if match:
            total = Decimal(match[1]) * (10000 if match[2] == '万元' else 1)
            return ('correct','amount') if total == Decimal(s.key) else ('wrong','amount')
    return 'pending', 'semantic_review'


def summarize(rows, families=FAMILIES, repeats=1, modes=MODES):
    result = {}
    for mode in modes:
        part = [r for r in rows if r['mode'] == mode]
        counts = Counter(r['status'] for r in part)
        planned = len(families) * 3 * repeats
        evaluated = counts['correct'] + counts['wrong']
        groups = {(r['family'], r.get('repeat',1), r['variant']):r['status'] for r in part}
        stats = dict(planned=planned, counts=dict(counts), coverage=evaluated/planned,
                     conditional_accuracy=counts['correct']/evaluated if evaluated else None,
                     end_to_end=counts['correct']/planned, missing=planned-len(part),
                     visible=sum(bool(r.get('messages') or r.get('external')) for r in part),
                     silence=sum(r['status']=='correct' and r.get('diagnosis')=='explicit_silence' for r in part),
                     errors=dict(Counter(r.get('diagnosis','unknown') for r in part if r['status']=='unavailable')),
                     by_family={f:dict(Counter(r['status'] for r in part if r['family']==f)) for f in families})
        for label, variants in [('flip','AB'), ('invariance','AC'), ('triplet','ABC')]:
            passed = sum(all(groups.get((f,n,v))=='correct' for v in variants)
                         for f,n in product(families,range(1,repeats+1)))
            stats[label] = dict(passed=passed, planned=len(families)*repeats)
        times = sorted(r['seconds'] for r in part if 'seconds' in r)
        stats['latency_seconds'] = {k:times[math.ceil(len(times)*q)-1] if times else None
                                    for k,q in [('p50',.5),('p95',.95)]}
        stats['output_tokens'] = sum(r.get('output_tokens',0) for r in part)
        stats['billed_cost'] = None  # The provider response exposes no settlement amount.
        result[mode] = stats
    return result


def save(root, rows):
    chat.write_json(root/'results.json', rows)
    path = root/'manifest.json'
    manifest = json.loads(path.read_text()) if path.exists() else {}
    families = manifest.get('families', CALIBRATION)
    if 'models' in manifest:
        summary = {model:summarize([r for r in rows if r['model']==model], families, manifest['repeats'], manifest.get('modes',MODES))
                   for model in manifest['models']}
    else:
        summary = summarize(rows, families)
    chat.write_json(root/'summary.json', summary)
    if 'models' in manifest:
        write_report(root, manifest, rows, summary)


def write_report(root, manifest, rows, summary):
    label = '实验组' if manifest.get('ablation') else '模型'
    detail = (f" 各组使用同一模型 {next(iter(manifest['settings'].values()))['model']}。"
              if manifest.get('ablation') else '')
    lines = ['# 模型逻辑评测', '', f"题集 {manifest['dataset']} · 每题 {manifest['repeats']} 次 · "
             f"已记录 {len(rows)}/{manifest['planned']} 项。{detail}", '',
             f'|{label}|路径|严格正确 / 已判|严格正确 / 计划|待评|不可用|未运行|A/B|A/C|三联组|',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for model, modes in summary.items():
        for mode, stats in modes.items():
            counts = Counter(stats['counts'])
            passed = counts['correct']
            groups = [f"{stats[k]['passed']}/{stats[k]['planned']}" for k in ('flip','invariance','triplet')]
            lines.append('| ' + ' | '.join(map(str,[model,mode,f"{passed}/{passed+counts['wrong']}",
                f"{passed}/{stats['planned']}", counts['pending'],counts['unavailable'],stats['missing'],*groups]))+' |')
    lines += ['', '## 同题配对', '', f'|路径|{label}甲|{label}乙|两者均对|仅甲对|仅乙对|两者均错|未共同判定|',
              '|---|---|---|---:|---:|---:|---:|---:|']
    by_key = {(r['model'],r['mode'],r['family'],r['variant'],r['repeat']):r['status'] for r in rows}
    for a,b in combinations(manifest['models'],2):
        for mode in manifest.get('modes',MODES):
            outcomes = Counter()
            for f,v,n in product(manifest['families'],'ABC',range(1,manifest['repeats']+1)):
                outcomes[tuple(by_key.get((model,mode,f,v,n)) for model in (a,b))] += 1
            both = [outcomes[x] for x in product(('correct','wrong'),repeat=2)]
            lines.append('| '+' | '.join(map(str,[mode,a,b,*both,sum(outcomes.values())-sum(both)]))+' |')
    lines += ['', '## 分题族', '', f'|{label}|路径|题族|正确|错误|待评|不可用|计划|',
              '|---|---|---|---:|---:|---:|---:|---:|']
    for model,modes in summary.items():
        for mode,stats in modes.items():
            for family,counts in stats['by_family'].items():
                lines.append('| '+' | '.join(map(str,[model,mode,family,*[counts.get(k,0) for k in
                    ('correct','wrong','pending','unavailable')],3*manifest['repeats']]))+' |')
    lines += ['', '## 错题与调用失败', '']
    for r in rows:
        if r['status'] in ('wrong','unavailable'):
            lines.append(f"- {r['id']} · {r['model']} · {r['family']} {r['variant']} · {r['mode']} · {r['diagnosis']}")
    lines += ['', '逐题输入与执行记录见 evidence.json。耗时 P50/P95、输出 token 及覆盖率见 summary.json。供应商未提供结算金额。']
    (root/'report.md').write_text('\n'.join(lines)+'\n')


def routes(selectors):
    chat.config_utils.load_dotenv(chat.ROOT/'.env')
    r = chat.model_routing.load_model_routing_config()
    configs = {}
    for selector in selectors:
        prefix, _, model = selector.partition('=')
        if prefix not in ('primary','fallback','second_fallback'):
            raise ValueError('use primary, fallback or second_fallback, optionally followed by =MODEL')
        model = model or getattr(r, prefix+'_model')
        if not model or model in configs:
            raise ValueError('missing or duplicate model')
        configs[model] = chat.model_client.OpenAICompatibleTextConfig(
            getattr(r,prefix+'_base_url'), model, getattr(r,prefix+'_api_key_env'),
            r.direct_primary_timeout_seconds or r.direct_timeout_seconds, max_output_tokens=r.direct_max_output_tokens,
            reasoning_effort=r.direct_reasoning_effort, usage_purpose='logic_calibration', usage_phase='primary')
    return configs


def dataset(split):
    return [scenario(f,v,split) for f,v in product(FAMILIES,'ABC')]


def fingerprint(cases):
    material = json.dumps([asdict(s) for s in cases], sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(material).hexdigest()


def evaluation_settings(cfg):
    wire = {'model':cfg.model,'reasoning_effort':cfg.reasoning_effort}
    chat.model_client.apply_text_thinking_override(wire,base_url=cfg.base_url)
    return dict(model=cfg.model, timeout=cfg.timeout, reasoning=cfg.reasoning_effort,
                wire_thinking={k:v for k,v in wire.items() if k!='model'}, max_output_tokens=cfg.max_output_tokens)


async def run(root, families, split, repeats, configs, seed, live, complete=chat.native_chat.complete, *, ablation=False):
    configs = dict(configs)
    for key, cfg in configs.items():
        if (key == 'deployed_glm' if ablation else chat.glm_group_reply.enabled(cfg.model)):
            routing = chat.model_routing.load_model_routing_config()
            configs[key] = replace(cfg, timeout=chat.glm_group_reply.round_timeout(routing.direct_timeout_seconds))
    cases = dataset(split)
    digest = fingerprint(cases)
    frozen = json.loads((chat.ROOT/'tests/fixtures/logic_suite_hashes.json').read_text())
    if digest != frozen[split]:
        raise ValueError('dataset differs from frozen version')
    selected = [s for s in cases if s.family in families]
    modes = ('loop',) if ablation else MODES
    jobs = list(product(selected, modes, range(1,repeats+1)))
    rng = random.Random(seed)
    rng.shuffle(jobs)
    schedule = []
    for s,mode,n in jobs:
        models = list(configs)
        rng.shuffle(models)
        for model in models:
            raw = json.dumps([seed, split, s.family,s.variant,mode,n,model])
            identifier = hashlib.sha256(raw.encode()).hexdigest()[:16]
            schedule.append((identifier,s,mode,n,model))
    root.mkdir(parents=True, exist_ok=False)
    chat.write_json(root/'manifest.json', dict(models=list(configs),dataset=split,suite_sha256=digest,
        seed=seed,repeats=repeats, families=list(families),planned=len(schedule),fallback=False,live=live,
        modes=modes, ablation=ablation, stage='context',turn_timeout=150,rounds=8,token_budget=chat.answer_agent.DEFAULT_TOKEN_BUDGET,
        settings={m:evaluation_settings(c) for m,c in configs.items()}, code_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(Path(__file__).parent.glob('*.py'))},
        order=[dict(id=i,family=s.family,variant=s.variant,mode=m,repeat=n,model=k) for i,s,m,n,k in schedule]))
    rows, packet = [], []
    save(root,rows)
    for identifier,s,mode,n,model in schedule:
        cfg = configs[model]
        use_glm = model == 'deployed_glm' if ablation else chat.glm_group_reply.enabled(cfg.model)
        arm = model if ablation else ('deployed_glm' if use_glm else 'control')
        prepared = prepare(s, arm) if mode=='loop' else None
        inputs = prepared.messages if prepared else direct_messages(s)
        if not live:
            continue
        start = time.monotonic()
        if prepared:
            row,_ = await chat.evaluate(s.case,prepared,cfg,complete=complete,production_style=not ablation,runtime_glm=use_glm,
                                        sandbox_factory=lambda c,p: FixtureTools(s,p))
        else:
            try:
                turn = await complete(inputs,[],config=cfg,allow_tools=False)
            except TimeoutError:
                turn = chat.native_chat.Turn(False, reason='timeout')
            except chat.native_chat.httpx.HTTPError:
                turn = chat.native_chat.Turn(False, reason='transport_error')
            content = turn.message.get('content','').strip()
            reason = turn.reason or ('truncated' if turn.truncated else '' if content and turn.ok else 'empty_response')
            row = dict(reason=reason, messages=[{'text':content}] if content else [], tools=[], external=[],
                       output_tokens=turn.output_tokens)
        status,why = classify(s,row,mode)
        record = dict(id=identifier,model=model,family=s.family,variant=s.variant,mode=mode,repeat=n,
                      status=status,diagnosis=why,seconds=round(time.monotonic()-start,3), **{
                      k:row[k] for k in ('reason','decision','messages','external','tools','output_tokens',
                                          'provider_calls','ledger') if k in row})
        rows.append(record)
        packet.append(dict(id=identifier, inputs=inputs,expected=s.key, possible=s.case.get('possible'),
                           observations=s.receipts, actual={k:row.get(k) for k in
                           ('decision','reason','tools','external','messages')}))
        save(root,rows)
        print(f'{len(rows)}/{len(schedule)} {model} {mode} {s.family} {status}',flush=True)
    packet.sort(key=lambda item:item['id'])
    chat.write_json(root/'evidence.json',packet)
    pending = {r['id'] for r in rows if r['status']=='pending'}
    chat.write_json(root/'review-packet.json',[r for r in packet if r['id'] in pending])
    chat.write_json(root/'decisions-template.json',{key:['',''] for key in sorted(pending)})


def review(root, decisions):
    rows = json.loads((root/'results.json').read_text())
    choices=json.loads(decisions.read_text())
    pending={r["id"]:r for r in rows if r['status']=='pending'}
    if set(choices)!=set(pending):
        raise ValueError('review must cover exactly the pending answers')
    for key,(status,note) in choices.items():
        if status not in {'correct','wrong'} or not note.strip():
            raise ValueError('expected verdict and supporting reason')
        pending[key].update(status=status,diagnosis=note)
    save(root,rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--family', choices=FAMILIES)
    parser.add_argument('--split', choices=('dev','blind'), default='dev')
    parser.add_argument('--ablation', nargs='+', choices=ABLATION_ARMS, help='compare loop variants on the primary model')
    parser.add_argument('--model', action='append', help='route or route=MODEL, repeatable')
    parser.add_argument('--seed', type=int, default=20261124)
    parser.add_argument('--repeats', type=int)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--live',action='store_true')
    action.add_argument('--plan',action='store_true')
    action.add_argument('--review',type=Path)
    args=parser.parse_args()
    if args.live or args.plan:
        repeats = args.repeats if args.repeats is not None else (2 if args.split=='blind' else 1)
        if repeats < 1:
            parser.error('--repeats must be positive')
        if args.ablation and (args.model or len(set(args.ablation))!=len(args.ablation)):
            parser.error('--ablation requires distinct arms on the configured primary model')
        configs = routes(args.model or ['primary'])
        if args.ablation:
            cfg = next(iter(configs.values()))
            configs = dict.fromkeys(args.ablation,cfg)
        asyncio.run(run(args.output, [args.family] if args.family else FAMILIES, args.split,
                        repeats, configs, args.seed, args.live, ablation=bool(args.ablation)))
    else:
        review(args.output,args.review)
