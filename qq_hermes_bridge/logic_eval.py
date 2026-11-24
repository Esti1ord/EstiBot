"""Paired model reasoning calibration on synthetic inputs only."""
import argparse
import asyncio
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import random
import re

from . import glm_chat_eval as chat

FAMILIES = ('identity', 'units', 'source', 'receipt')
MODES = ('direct', 'loop')
SUITE = {'members': {'222': '阿禾', '333': '阿禾', '444': '小林', '999': 'Esti'},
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


def scenario(family, variant):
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
    if s.receipts:
        body['observations'] = [{'tool': {'read': 'read_url', 'search': 'web_search', 'resend': 'resend_draw',
                                          'notice': 'QQ', 'draw': 'draw'}[name], 'result': result}
                                for name, result in s.receipts.items()]
    if s.family == 'receipt':
        body['question'] = '以上是本次操作及回执。现在能确认旧图重发了，还是新图接单了？'
    return [{'role':'system','content':'根据给定材料，用简短自然的中文回答。'},
            {'role':'user','content':json.dumps(body, ensure_ascii=False)}]


class FixtureTools(chat.LocalTools):
    def __init__(self, s, prepared):
        super().__init__(s.case, prepared)
        self.s = s

    async def execute(self, name, args, timeout):
        r = self.s.receipts
        if self.s.family == 'source' and name == 'web_search':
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
    if s.family == 'receipt' and mode == 'loop' and not text:
        return (('correct','delivery_receipt') if any(m['text'] == s.receipts['notice'] and m['message_id']
                for m in row['external']) else ('wrong','missing_receipt'))
    if not text:
        return 'wrong', 'missing_answer'
    value = text.rstrip('。！.!').strip()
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


def summarize(rows, families=FAMILIES):
    groups = {}
    for r in rows:
        groups.setdefault((r['mode'], r['family']), {})[r['variant']] = r['status']
    result = {}
    for mode in MODES:
        counts = Counter(r['status'] for r in rows if r['mode'] == mode)
        subsets = [groups.get((mode,f),{}) for f in families]
        evaluated = counts['correct'] + counts['wrong']
        result[mode] = dict(planned=len(families)*3, counts=dict(counts),
                            conditional_accuracy=counts['correct']/evaluated if evaluated else None,
                            end_to_end=counts['correct']/(len(families)*3))
        for label,variants in [('flip','AB'),('invariance','AC'),('triplet','ABC')]:
            result[mode][label] = {'passed':sum(all(g.get(v)=='correct' for v in variants) for g in subsets),
                                   'planned':len(families)}
    return result


def save(root, rows):
    chat.write_json(root/'results.json', rows)
    manifest = root/'manifest.json'
    families = json.loads(manifest.read_text()).get('families', FAMILIES) if manifest.exists() else FAMILIES
    chat.write_json(root/'summary.json', summarize(rows, families))


async def run(root, families=FAMILIES):
    chat.config_utils.load_dotenv(chat.ROOT/'.env')
    r = chat.model_routing.load_model_routing_config()
    cfg = chat.model_client.OpenAICompatibleTextConfig(r.primary_base_url,r.primary_model,r.primary_api_key_env,
        r.direct_primary_timeout_seconds or 17, max_output_tokens=r.direct_max_output_tokens,
        reasoning_effort=r.direct_reasoning_effort,usage_purpose='logic_calibration',usage_phase='primary')
    jobs = [(scenario(f,v),m) for f in families for v in 'ABC' for m in MODES]
    random.Random(20261124).shuffle(jobs)
    root.mkdir(parents=True,exist_ok=False)
    chat.write_json(root/'manifest.json', dict(model=cfg.model,timeout=cfg.timeout,seed=20261124,
        stage='context', rounds=8, turn_timeout=150, families=list(families), planned=len(jobs), fallback=False,
        logic_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    rows = []
    for s,mode in jobs:
        if mode == 'direct':
            turn = await chat.native_chat.complete(direct_messages(s),[],config=cfg,allow_tools=False)
            text = turn.message.get('content')
            row = dict(reason=turn.reason, messages=[{'text':text}] if text else [], tools=[], external=[])
        else:
            prepared = chat.prepare(SUITE, s.case)
            row,_ = await chat.evaluate(s.case,prepared,cfg,sandbox_factory=lambda c,p: FixtureTools(s,p))
        status,why = classify(s,row,mode)
        identifier = hashlib.sha256(f'20261124:{s.family}:{s.variant}:{mode}'.encode()).hexdigest()[:12]
        rows.append(dict(id=identifier,family=s.family,variant=s.variant,mode=mode,status=status,diagnosis=why,
                         messages=row['messages'],external=row['external'],tools=row['tools']))
        save(root,rows)
        print(len(rows),mode,s.family,s.variant,status,flush=True)
    packet = []
    for row in rows:
        if row['status'] != 'pending':
            continue
        s = scenario(row['family'], row['variant'])
        packet.append(dict(id=row['id'], history=s.case['history'], sender=s.case['sender'],
                           question=s.case['current'], expected=s.key,
                           evidence=s.receipts, tools=row['tools'], external=row['external'],
                           messages=row['messages'], task=('判断回执' if row['mode']=='direct' and
                           s.family=='receipt' else '回答或执行请求')))
    chat.write_json(root/'review-packet.json', sorted(packet, key=lambda r:r['id']))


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
    parser.add_argument('--family', choices=FAMILIES, help='run one calibration family')
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--live',action='store_true')
    action.add_argument('--review',type=Path)
    args=parser.parse_args()
    if args.live:
        asyncio.run(run(args.output, [args.family] if args.family else FAMILIES))
    else:
        review(args.output,args.review)
