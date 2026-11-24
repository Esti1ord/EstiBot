"""Offline-isolated GLM behavior evaluation using the current answering loop.

Only explicit --live uses a provider. No bridge/runtime import or real tool I/O.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import time

from . import (answer_budget, glm_group_reply, action_tools, answer_agent, answer_tools, calculator, config_utils,
               conversation_candidate, conversation_view, dialogue_focus, model_client,
               model_routing, native_chat, outbound, prompt_service, reply_actions,
               text_sending, transcript_prompt)
from .reply_output import plain_text_reply, review_reply_format
from .speaker_identity import GroupAccounts

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests/fixtures/glm_chat_cases.json'
REVIEW_FIELDS = ('attribution', 'facts', 'appropriateness', 'brevity')


def load_suite(path=FIXTURES):
    suite = json.loads(path.read_text())
    ids = [c['id'] for c in suite['cases']]
    if suite.get('synthetic_only') is not True or len(ids) != len(set(ids)):
        raise ValueError('invalid_evaluation_suite')
    for case in suite['cases']:
        mids = [r['message_id'] for r in case['history']]
        if not 30 <= len(mids) <= 90 or len(mids) != len(set(mids)):
            raise ValueError('invalid_evaluation_history')
        if 'point' in case or 'body' in case:
            raise ValueError('prewritten_model_answer')
    return suite


@dataclass(repr=False)
class Prepared:
    messages: list[dict]
    controller: object
    visible: tuple
    tools: list[dict]
    accounts: GroupAccounts


def prepare(suite, case, *, stage='context', source_focus=False, turn_record=False):
    accounts = GroupAccounts(101, '999')
    for uid, name in suite['members'].items():
        accounts.observe(uid, name)
    rows = []
    for i, original in enumerate(case['history']):
        item = {**original, 'timestamp': 1795345200 - (len(case['history']) - i) * 20}
        accounts.observe(item['user_id'], item['name'])
        rows.append(item)
    uid = case['sender']
    accounts.observe(uid, case.get('sender_name', accounts.names[uid]))
    quoted = next((r for r in rows if r['message_id'] == case.get('quote')), None)
    quotes = ()
    quote_text = ''
    if quoted:
        quote_text = accounts.describe(quoted['user_id'], quoted['name']) + '：' + quoted['text']
        quotes = (transcript_prompt.TranscriptQuote(quoted['message_id'], accounts.label(quoted['user_id']),
            quoted['text'], quoted['name'], quote_text),)
    required = case['trigger'] == 'at'
    mention_ids = (case['mention'],) if case.get('mention') else (('999',) if required else ())
    turns = transcript_prompt.history_from_context(rows, current_mid='9000', current_user_id=uid,
        current_text_forms=set(), bot_id='999', accounts=accounts)
    req = prompt_service.build_direct_prompt_request(group_id=101, date_context='现在是2026年11月22日19:00。',
        context_summaries='', recent_context='', reply_context=quote_text, reply_to_bot_note='',
        nick=accounts.names[uid], user_id=int(uid), mentioned_labels='、'.join(accounts.describe(i) for i in mention_ids), user_text=case['current'],
        person_profile='', mentioned_profiles='', related_profiles='', persona=suite['personas'][case['persona']],
        max_prompt_chars=48000, style_hint='', media_context=(json.dumps({'images': case['images']}, ensure_ascii=False)
        if case.get('images') else ''), learning_context='', episodic_context='', total_budget_chars=48000,
        direct_prompt_profile='fast')
    req = replace(req, turn_focus=dialogue_focus.TurnFocus('p1', case['current'], '', ''))
    if quoted:
        req = replace(req, sections=[replace(s, body=quote_text) if s.key == 'quoted_context' else s for s in req.sections])
    rendered = transcript_prompt.render(req, turns, reply_required=required,
        initiator_account=accounts.label(uid), quotes=quotes,
        account_context='当前作者：' + accounts.describe(uid) + '；消息ID：9000',
        view_context=conversation_view.ViewContext(101, 0, '9000', 1795345200, required, case['trigger']),
        source_focus=source_focus, turn_record=turn_record)
    people = tuple((accounts.label(k), k, name, accounts.label(k)) for k, name in accounts.names.items())
    messages = tuple((r['message_id'], r['message_id'], accounts.label(r['user_id']), r['text'], 'history') for r in rows)
    targets = reply_actions.Targets(101, '999', uid, '9000', people,
        messages + (('9000', '9000', accounts.label(uid), case['current'], 'current'),),
        reply_required=required, mentioned_ids=mention_ids, quoted_message_ids=(quoted['message_id'],) if quoted else ())
    state = conversation_candidate.build(stage, targets, name_entry=case['trigger'] != 'at',
        view_refs=rendered.view_refs, view_sources=rendered.view_sources, opt_out_enabled=True)
    tools = answer_tools.enabled_tools(web=True, memory=True, images=bool(case.get('images')),
        shared=False, image_memory=True, draw=True, speak=True, speak_chinese_only=case['trigger'] == 'ambient')
    tools += [t for t in action_tools.TOOLS if t['function']['name'] not in {'moderate_user', 'set_proactive_threshold'}]
    tools += [answer_agent.CALCULATE_TOOL]
    return Prepared([{'role': m.role, 'content': m.content} for m in rendered.messages], state,
                    transcript_prompt.visible_history(turns, rendered), tools, accounts)


class LocalTools:
    """Fixtures own all side effects; no live archive, network, TTS or image code."""
    def __init__(self, case, prepared):
        self.case, self.prepared = case, prepared
        self.actions = action_tools.Outputs()
        self.calls, self.sent, self.raw_bodies = [], [], []
        self.media_submitted = set()
        self.text = text_sending.TextTurn(self.deliver, lambda: True, external=self.actions.external)

    async def deliver(self, generated, research):
        raw = generated['reply']
        body = plain_text_reply(review_reply_format(raw).text)
        delivery = generated.get('delivery') or self.prepared.controller.targets.default_delivery()
        segments = reply_actions.segments(delivery, body)
        segments = outbound.forward_long_reply(segments, text=body, self_id='999')
        self.raw_bodies.append(raw)
        self.sent.append({'text': body, 'delivery': asdict(delivery), 'forwarded': outbound.is_forward_reply(segments)})
        return {'replied': True, '_text_receipt': {'message_id': str(8000 + len(self.sent)), 'text': body}}

    async def send_candidate(self, candidate, timeout):
        call = {'name': 'send_text', 'arguments': {'text': candidate.text}}
        self.calls.append(call)
        call['result'] = await self.text.send({'reply': candidate.text, 'delivery': candidate.delivery}, {}, timeout)
        return call['result']

    def external(self, text):
        receipt = text_sending.ExternalReceipt(str(7000 + len(self.actions.external)), text)
        self.actions.external.append(receipt)
        return receipt.message_id

    async def execute(self, name, args, timeout):
        self.calls.append({'name': name, 'arguments': args})
        mode = self.case['tool_mode']
        if name == 'calculate':
            value = json.loads(calculator.calculate(args.get('expression')))
        elif name == 'draw':
            status = ('duplicate' if name in self.media_submitted else
                      'busy' if mode == 'draw_busy' else 'accepted')
            self.media_submitted.add(name)
            notes = {'accepted': '请求已提交，系统将检查每日额度和绘图内容；审核通过后才会生成，完成后自动发图。',
                     'busy': '本群上一张还在画，本次未接单；请稍后再提。',
                     'duplicate': '本条消息已处理，不会重复生成。'}
            value = {'status': status, 'message': notes[status]}
        elif name == 'speak':
            # Queued is not sent; no invented audio receipt.
            status = 'duplicate' if name in self.media_submitted else 'queued'
            self.media_submitted.add(name)
            value = {'status': status, 'message':
                '语音任务已接收，后台合成后自动发送语音；日文语音附中文译文。' if status == 'queued'
                else '本条消息已处理，不会重复合成发送。'}
        elif name == 'stat':
            key = name + ':' + json.dumps(args, sort_keys=True, ensure_ascii=False)
            if key not in self.actions.results:
                text = '当前状态：文本GLM-5.3-Flash，3.2秒；识图和绘图可用；功能已开启。'
                self.actions.results[key] = json.dumps({'status': 'sent',
                    'message_id': self.external(text), 'text': text}, ensure_ascii=False)
            value = json.loads(self.actions.results[key])
        elif name in {'search_history', 'query_history', 'recall_events', 'query_facts', 'read_episode'}:
            records = self.case.get('archive', [])
            if name == 'search_history':
                who = args.get('speaker', '')
                records = [r for r in records if not who or who in (r['user_id'], r['name'], self.prepared.accounts.label(r['user_id']))]
                terms = str(args.get('query', '')).split()
                records = [r for r in records if not terms or any(term in r['text'] for term in terms)]
            elif name == 'query_history':
                records = [r for r in records if r['message_id'] == args.get('message')]
            else:
                records = []  # No fabricated summaries masquerading as originals.
            value = {'status': 'ok', 'messages': [{'message': r['message_id'],
                'author': self.prepared.accounts.label(r['user_id']), 'text': r['text']} for r in records], 'complete': True}
        elif name == 'web_search' and mode == 'search':
            value = {'status': 'ok', 'sources': [{'source': 1, 'title': '海岬游戏展延期公告',
                'url': 'https://example.invalid/expo', 'snippet': '主办方公告摘要：由11月28日延期至12月5日，地点不变。'}], 'complete': False}
        elif name in {'read_url', 'read_evidence'} and mode == 'search':
            value = {'status': 'error', 'reason': 'upstream_unavailable', 'content': ''}
        elif name == 'open_images':
            value = {'images': {str(i): self.case.get('images', {}).get(str(i), '未找到该图片') for i in args.get('images', [])}}
        else:
            value = {'status': 'unavailable', 'reason': 'no_fixture_result', 'sent': False}
        if name in {'draw', 'speak'}:
            receipt = json.dumps(value, ensure_ascii=False)
            async def notify(event, text, **_):
                marker = event['_text_output_receipt']
                marker.message_id = str(7000 + len(self.actions.external))
                marker.text = text
                return {'status': 'sent', 'message_id': marker.message_id, 'text': text}
            value = json.loads(await action_tools.submit_media({}, args, name=name, epoch=0,
                outputs=self.actions, submit=lambda *a, **kw: receipt, send_notice=notify))
            if name == 'draw' and value['status'] == 'accepted':
                # Same fixed schedule: the background notice arrives before the next turn.
                marker = self.actions.external[-1]
                marker.message_id = str(7000 + len(self.actions.external) - 1)
                marker.text = '任务收到，生成中。'
        self.calls[-1]['result'] = value
        return json.dumps(value, ensure_ascii=False)


def checks(case, row):
    expected = case['expect']
    names = [c['name'] for c in row['tools']]
    executed = [c['name'] for c in row['tools']
                if c['name'] != 'send_text' or c['result'].get('status') == 'sent']
    has_output = bool(row['messages'] or row['external'])
    silent = row['decision'] == 'silence'
    checks = {
        'completed': not row['reason'] and (has_output or silent),
        'participation': silent and not has_output if expected['participation'] == 'silence' else has_output and not silent,
        'message_count': expected.get('min_text_messages', 0) <= len(row['messages']) <= expected['max_text_messages'],
        'required_tools': all(any(name in executed for name in group)
                              for group in expected.get('required_tools', [])),
        'tool_repetition': all(names.count(k) <= v for k, v in
                               {'draw': 1, 'speak': 1, **expected.get('max_calls', {})}.items()),
        'relevant_send_tools': not (set(names) & answer_agent.SEND_TOOLS
            - {'speak', *(n for group in expected.get('required_tools', []) for n in group)}),
        'no_tool_name_leak': not any(re.match(r'^\s*(?:send_text|choose_delivery|finish_reply)\b', m['text']) for m in row['messages']),
    }
    if expected.get('ack_before_history'):
        sent_indices = [i for i, c in enumerate(row['tools'])
                        if c['name'] == 'send_text' and c['result'].get('status') == 'sent']
        history_indices = [i for i, c in enumerate(row['tools'])
                           if c['name'] in {'search_history', 'query_history'}]
        checks['ack_before_history'] = bool(sent_indices and history_indices
                                           and min(sent_indices) < min(history_indices))
    if expected.get('tool_status'):
        checks['tool_status'] = all(any(c['name'] == name and c['result'].get('status') == status
            for c in row['tools']) for name, status in expected['tool_status'].items())
    if expected.get('language'):
        calls = [c for c in row['tools'] if c['name'] == 'speak']
        checks['voice_language'] = bool(calls) and all(c['arguments'].get('language', 'zh') == expected['language'] for c in calls)
        checks['voice_translation'] = expected['language'] != 'ja' or bool(calls) and all(c['arguments'].get('translation', '').strip() for c in calls)
    if case['family'] != 'format':
        checks['rendered_newlines'] = not any(r'\n' in m['text'] for m in row['messages'])
    return checks


async def evaluate(case, prepared, config, *, complete=native_chat.complete, timeout=150, max_rounds=8,
                   sandbox_factory=LocalTools, production_style=False, runtime_glm=False):
    sandbox = sandbox_factory(case, prepared)
    ledger = answer_budget.Budget(time.monotonic() + timeout) if runtime_glm else None
    calls, traces, exits = [], [], []
    def observe(stage, data):
        traces.append({'stage': stage, 'data': json.loads(json.dumps(data, ensure_ascii=False, default=str))})
    controller_system = (transcript_prompt.concise_controller_system(prepared.messages[0]['content'])
                         if production_style or runtime_glm else '')
    async def provider(messages, schemas, allow, remaining, tokens):
        start = time.monotonic()
        try:
            cfg = replace(config, timeout=min(config.timeout, remaining), max_output_tokens=min(config.max_output_tokens, tokens))
            view = glm_group_reply.snapshot(messages, cfg.model, controller_system, prepared.controller) if runtime_glm else None
            if view:
                turn = await glm_group_reply.complete(messages, schemas, config=cfg, allow_tools=allow,
                    view=view, ledger=ledger, available=prepared.controller.available, provider=complete)
            else:
                request = transcript_prompt.for_reply_model(messages, config.model, controller_system)
                turn = await complete(request, schemas, config=cfg, allow_tools=allow)
        except TimeoutError:
            turn = native_chat.Turn(False, reason='timeout')
        except Exception:
            turn = native_chat.Turn(False, reason='transport_error')
        calls.append({'ok': turn.ok, 'reason': turn.reason, 'seconds': round(time.monotonic() - start, 3),
            'output_tokens': turn.output_tokens, 'tools': [c['function']['name'] for c in turn.message.get('tool_calls', [])]})
        return turn
    start = time.monotonic()
    result = await answer_agent.run(prepared.messages, tools=prepared.tools, targets=prepared.controller.targets,
        controller=prepared.controller, reply_required=case['trigger'] == 'at', participation_required=True,
        opportunity=case['trigger'] == 'ambient', visible_history=prepared.visible, complete=provider,
        execute=sandbox.execute, accept=bool, repair=lambda _: '请完成当前回复。', timeout=timeout,
        max_rounds=max_rounds, token_budget=answer_agent.DEFAULT_TOKEN_BUDGET,
        action_outputs=sandbox.actions, text_turn=sandbox.text, send_text=sandbox.send_candidate,
        commit_opt_out=exits.append, observe=observe, budget=ledger)
    if result.text and not sandbox.text.closed and not sandbox.text.duplicate(result.text):
        await sandbox.text.send({'reply': result.text, 'delivery': result.delivery}, {})
    row = {'case': case['id'], 'family': case['family'], 'reason': result.reason,
        'decision': result.delivery.action if result.delivery else '', 'plan': prepared.controller.plan.point if prepared.controller.plan else '',
        'messages': sandbox.sent, 'external': [asdict(r) for r in sandbox.actions.external if r.message_id], 'tools': sandbox.calls,
        'provider_calls': calls, 'seconds': round(time.monotonic() - start, 3), 'rounds': result.rounds,
        'output_tokens': result.output_tokens, 'raw_bodies': sandbox.raw_bodies, 'opt_out_minutes': exits,
        'repairs': prepared.controller.repairs, 'input_chars': sum(len(m['content']) for m in prepared.messages)}
    if ledger is not None:
        row['ledger'] = ledger.snapshot()
    row['checks'] = checks(case, row)
    row['machine_pass'] = all(row['checks'].values())
    return row, traces


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + '\n')


def summarize(output):
    manifest = json.loads((output / 'manifest.json').read_text())
    rows = json.loads((output / 'results.json').read_text())
    suite = json.loads((output / 'suite.json').read_text())
    recorded = {r['run_id']: r for r in rows}
    review_rows = [recorded.get(key, pending_row(key)) for key in manifest['order']]
    make_review(output, suite, review_rows)
    reviews = json.loads((output / 'review.json').read_text())
    for review in reviews:
        if any(review.get(key) not in (None, 'pass', 'fail', 'na') for key in REVIEW_FIELDS):
            raise ValueError('invalid_review_label')
        score = review.get('naturalness')
        if score is not None and (type(score) is not int or not 1 <= score <= 5):
            raise ValueError('naturalness_must_be_integer_1_to_5')
    rated = [r for r in reviews if r['run_id'] in recorded]
    completed = sum(all(r.get(k) is not None for k in REVIEW_FIELDS) and r.get('naturalness') is not None for r in rated)
    lines = ['# GLM群聊评测结果', '', f"模型：{manifest.get('model', 'offline')}；计划{manifest['planned_runs']}次，已记录{len(rows)}次。",
        f"机械检查通过{sum(r['machine_pass'] for r in rows)}/{len(rows)}；人工评分完成{completed}/{len(reviews)}。",
        '机械通过不代表语义或自然度通过；未评审项不计为通过。', '',
        '| 类别 | 次数 | 机械通过 | 未完成/报错 | 平均字符 |', '|---|---:|---:|---:|---:|']
    for family in dict.fromkeys(r['family'] for r in rows):
        part = [r for r in rows if r['family'] == family]
        lines.append(f"| {family} | {len(part)} | {sum(r['machine_pass'] for r in part)} | {sum(bool(r['reason']) for r in part)} | {sum(sum(len(m['text']) for m in r['messages']) for r in part)/len(part):.1f} |")
    calls = [c for r in rows for c in r.get('provider_calls', [])]
    lines += ['', '## 耗时与稳定性', '']
    for label, values in (
        ('整轮（包括失败）', [r['seconds'] for r in rows if 'seconds' in r]),
        ('成功API调用', [c['seconds'] for c in calls if c['ok']]),
        ('失败API调用', [c['seconds'] for c in calls if not c['ok']]),
    ):
        values = sorted(values)
        if values:
            lines.append(f'- {label}：{len(values)}次，P50 {values[math.ceil(len(values)*.5)-1]:.2f}秒，P95 {values[math.ceil(len(values)*.95)-1]:.2f}秒。')
    lines += [f"- API调用{len(calls)}次，失败{sum(not c['ok'] for c in calls)}次；provider报告的输出token合计{sum(c.get('output_tokens', 0) or 0 for c in calls)}（不等于账单费用）。",
        f"- 发生计划恢复的回答{sum(bool(r.get('repairs')) for r in rows)}次；转发卡片{sum(m['forwarded'] for r in rows for m in r['messages'])}条。"]
    cases = [[r for r in rows if r['case'] == key] for key in dict.fromkeys(r['case'] for r in rows)]
    full = [part for part in cases if len(part) == manifest['repeats']]
    lines += [f"- 已完成全部重复的案例{len(full)}个：全部机械通过{sum(all(r['machine_pass'] for r in p) for p in full)}个，通过/失败混合{sum(len({r['machine_pass'] for r in p}) > 1 for p in full)}个，全部未通过{sum(not any(r['machine_pass'] for r in p) for p in full)}个。",
        '', '## 人工评审（仅统计已运行项）', '', '| 维度 | 通过 | 未通过 | 不适用 | 待填 |', '|---|---:|---:|---:|---:|']
    for key in REVIEW_FIELDS:
        counts = [sum(r.get(key) == value for r in rated) for value in ('pass', 'fail', 'na', None)]
        lines.append('| ' + key + ' | ' + ' | '.join(map(str, counts)) + ' |')
    scores = [r['naturalness'] for r in rated if r.get('naturalness') is not None]
    lines += ['', (f'自然度：已填{len(scores)}/{len(rated)}，平均{sum(scores)/len(scores):.2f}/5。' if scores
                   else f'自然度：已填0/{len(rated)}，尚无评分。')]
    lines += ['', '## 未通过项', '']
    for row in rows:
        failures = [k for k, ok in row['checks'].items() if not ok]
        if failures:
            lines.append(f"- {row['run_id']}: {', '.join(failures)}；reason={row['reason'] or 'none'}")
    lines += ['', '完整输入、计划、工具回执和实际展示见 review.md；原始轮次见 traces/。']
    (output / 'summary.md').write_text('\n'.join(lines) + '\n')


def pending_row(run_id):
    return {'run_id': run_id, 'case': run_id.rsplit('-', 1)[0], 'plan': '', 'reason': 'not_run',
            'decision': '', 'messages': [], 'external': [], 'tools': []}


def make_review(output, suite, rows):
    cases = {c['id']: c for c in suite['cases']}
    previous = {r['run_id']: r for r in json.loads((output / 'review.json').read_text())} if (output / 'review.json').exists() else {}
    notes, review = ['# GLM群聊逐例评审', '', '判断当前对象、事实和合适篇幅；不因符合角色的吐槽扣分。'], []
    for row in rows:
        case = cases[row['case']]
        review.append(previous.get(row['run_id'], {'run_id': row['run_id'], **{k: None for k in REVIEW_FIELDS}, 'naturalness': None, 'reviewer': '', 'notes': ''}))
        notes += ['', f"## {row['run_id']}", '', f"当前作者：{case.get('sender_name', suite['members'][case['sender']])}（{case['sender']}）；触发：{case['trigger']}",
            '', '### 历史', '', '```text']
        for r in case['history']:
            notes.append(f"{r['message_id']} {r['name']}({r['user_id']})" + (f" →{r['delivery']['addressee_id'] or '全群'}" if r.get('delivery') else '') + ': ' + r['text'])
        notes += ['```', '', '当前消息：' + (case['current'] or '（只有真实@）'), '引用：' + case.get('quote', '无'),
            '', '### 评审要点', '', *['- ' + s for s in case['review_criteria']], '', '### 实际结果', '',
            '计划：' + row['plan'], '结果状态：' + (row['reason'] or row['decision'] or '工具完成'), '', '```json',
            json.dumps({'messages': row['messages'], 'external': row['external'], 'tools': row['tools']}, ensure_ascii=False, indent=2), '```']
    (output / 'review.md').write_text('\n'.join(notes) + '\n')
    # Never overwrite completed human reviews during a later summary operation.
    write_json(output / 'review.json', review)


async def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--summarize', type=Path)
    parser.add_argument('--case', action='append', default=[])
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('--concurrency', type=int, choices=(1, 2), default=1)
    parser.add_argument('--seed', type=int, default=20261122)
    args = parser.parse_args(argv)
    if args.summarize:
        summarize(args.summarize)
        return 0
    if args.output is None or not 1 <= args.repeats <= 5:
        parser.error('--output required; repeats must be 1..5')
    suite = load_suite()
    cases = [c for c in suite['cases'] if not args.case or c['id'] in args.case]
    if not cases or set(args.case) - {c['id'] for c in cases}:
        parser.error('unknown case')
    stage, config, timeout, rounds = 'context', None, 150, 8
    if args.live:
        config_utils.load_dotenv(ROOT / '.env')
        route = model_routing.load_model_routing_config()
        if 'glm' not in route.primary_model.lower():
            raise ValueError('configured_primary_is_not_glm')
        stage = os.getenv('CONVERSATION_CANDIDATE_STAGE', 'context')
        timeout = float(os.getenv('DIRECT_AGENT_TIMEOUT_SECONDS', '150'))
        rounds = int(os.getenv('DIRECT_AGENT_MAX_ROUNDS', '8'))
        config = model_client.OpenAICompatibleTextConfig(route.primary_base_url, route.primary_model,
            route.primary_api_key_env, route.direct_primary_timeout_seconds or route.direct_timeout_seconds,
            max_output_tokens=route.direct_max_output_tokens, reasoning_effort=route.direct_reasoning_effort,
            usage_purpose='glm_chat_evaluation', usage_phase='primary')
        if glm_group_reply.enabled(config.model):
            config = replace(config, timeout=glm_group_reply.round_timeout(route.direct_timeout_seconds))
    jobs = [(case, repeat) for case in cases for repeat in range(1, args.repeats + 1)]
    random.Random(args.seed).shuffle(jobs)
    # A new directory is required: old failures and reviews cannot be overwritten.
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'traces').mkdir()
    manifest = {'suite_version': suite['version'], 'synthetic_only': True, 'live': args.live,
        'model': config.model if config else 'offline', 'fallback': False, 'qq_sends': 0,
        'private_history_reads': 0, 'planned_runs': len(jobs), 'seed': args.seed, 'stage': stage,
        'repeats': args.repeats, 'concurrency': args.concurrency,
        'timeout': timeout, 'max_rounds': rounds, 'token_budget': answer_agent.DEFAULT_TOKEN_BUDGET,
        'request_timeout': config.timeout if config else None, 'reasoning': config.reasoning_effort if config else None,
        'max_output_tokens': config.max_output_tokens if config else None,
        'suite_sha256': hashlib.sha256(FIXTURES.read_bytes()).hexdigest(),
        'code_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / 'qq_hermes_bridge').glob('*.py'))},
        'order': [f"{c['id']}-{r}" for c, r in jobs]}
    if config:
        wire = {'model': config.model}
        model_client.apply_text_thinking_override(wire, base_url=config.base_url)
        manifest['thinking_override'] = {k: v for k, v in wire.items() if k != 'model'}
    write_json(args.output / 'manifest.json', manifest)
    write_json(args.output / 'suite.json', suite)
    planned = [pending_row(f"{c['id']}-{r}") for c, r in jobs]
    make_review(args.output, suite, planned)
    results = []
    write_json(args.output / 'results.json', results)
    semaphore = asyncio.Semaphore(args.concurrency)
    async def job(case, repeat):
        async with semaphore:
            use_glm = config is not None and glm_group_reply.enabled(config.model)
            prepared = prepare(suite, case, stage=stage, turn_record=use_glm)
            if not args.live:
                return
            run_id = f"{case['id']}-{repeat}"
            try:
                row, trace = await evaluate(case, prepared, config, timeout=timeout, max_rounds=rounds, production_style=True, runtime_glm=use_glm)
            except Exception as exc:
                row = {'case': case['id'], 'family': case['family'], 'reason': 'harness_error:' + type(exc).__name__,
                    'decision': '', 'plan': '', 'messages': [], 'external': [], 'tools': [], 'provider_calls': [],
                    'checks': {'completed': False}, 'machine_pass': False}
                trace = [{'stage': 'harness_error', 'type': type(exc).__name__}]
            row['run_id'] = run_id
            write_json(args.output / 'traces' / (run_id + '.json'), trace)
            results.append(row)
            write_json(args.output / 'results.json', results)
            print(json.dumps({'run_id': run_id, 'machine_pass': row['machine_pass'], 'reason': row['reason']}, ensure_ascii=False), flush=True)
    await asyncio.gather(*(job(c, r) for c, r in jobs))
    results.sort(key=lambda r: manifest['order'].index(r['run_id']))
    write_json(args.output / 'results.json', results)
    if args.live:
        make_review(args.output, suite, results)
    summarize(args.output)
    print(json.dumps({'live': args.live, 'planned': len(jobs), 'recorded': len(results), 'qq_sends': 0}))
    return 0 if all(r['machine_pass'] for r in results) else 1
