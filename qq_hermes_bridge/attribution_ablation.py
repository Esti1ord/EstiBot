"""Synthetic-only, paired attribution experiments around the real answering loop."""
from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import random
import re
import time

from . import glm_chat_eval as ev, model_client, model_routing, native_chat, config_utils

FIXTURES = ev.ROOT / 'tests/fixtures/attribution_ablation_cases.json'
ARMS = ('baseline', 'short_labels', 'author_index', 'native_names', 'evidence_first')
OPTIMIZATION_ARMS = ('source_focus', 'clean_locator', 'metadata_scope', 'directory_names', 'current_author_field', 'reply_ownership', 'history_window', 'speaker_blocks', 'peer_focus', 'source_brief', 'relative_speakers', 'configured_backup', 'history_document')
NATURAL_CASES = ('same_display_name', 'renamed_member', 'same_phrase_owner', 'same_phrase_other',
                 'reporter_not_subject', 'explicit_quote_over_latest', 'forwarded_to_bot', 'screenshot_roles')
METADATA_READING_GUIDE = (
    '【本轮信息视图 v1】\n'
    'author、message、self及引用、发送关系是平台记录的身份与来源信息；text和name是消息资料。'
    '原话的作者可以确定，原话中的观点、转述和承诺仍按内容理解。'
    'ref定位本视图，消息ID用于查阅原话；recent是原话，catalog是已有材料，self_events是本账号及平台记录。'
    'kind/basis说明来源，completeness说明可见范围；本轮快照不是完整归档。\n'
)
LOCATOR_RULE = ('定位当前请求所需的群聊原话，不回答问题。仅返回JSON对象，唯一字段message_ids，'
                '值为相关原话的message字符串数组，最多4条；没有相关原话时为空数组。')


def history_record(message):
    match = re.search(r'^#\d+ (\{.*\})$', message.get('content', ''), re.M)
    return json.loads(match[1]) if match else None


def mapped(value, mapping):
    if isinstance(value, str):
        for before, after in mapping.items():
            value = value.replace(before, after)
        return value
    if isinstance(value, list):
        return [mapped(v, mapping) for v in value]
    if isinstance(value, dict):
        return {k: mapped(v, mapping) for k, v in value.items()}
    return value


def history_document(messages, sources, people):
    """Collect consecutive historical records, preserving their wire order and content."""
    projected = ev.conversation_view.directory_history(sources, people)
    history = {projected.get(source.prompt_text(), source.prompt_text()) for source in sources
               if source.metadata.kind == "message" and source.content.startswith("#")}
    result = []
    block = []
    for message in messages:
        content = message.get("content")
        if message.get("role") == "user" and isinstance(content, str) and content in history:
            block.append(content)
        else:
            if block:
                result.append({"role": "user", "content": "\n".join(block)})
                block = []
            result.append(message)
    if block:
        result.append({"role": "user", "content": "\n".join(block)})
    return result


class Adapter:
    def __init__(self, arm, prepared, *, complete=native_chat.complete):
        self.arm, self.prepared, self.complete = arm, prepared, complete
        labels = sorted(prepared.accounts.label(uid) for uid in prepared.accounts.names)
        self.aliases = {label: f'member_{i:02d}' for i, label in enumerate(labels, 1)}
        self.current_author = prepared.accounts.label(prepared.controller.targets.initiator_id)
        if arm == 'relative_speakers':
            directory = {label: name for _, _, name, label in prepared.controller.targets.people}
            bot = prepared.accounts.label(prepared.controller.targets.self_id)
            self.aliases = {label: ('提问者本人' if label == self.current_author else
                                    '机器人自己' if label == bot else
                                    f'其他同名群友{i}' if directory[label] == directory[self.current_author]
                                    else f'其他群友{i}') for i, label in enumerate(labels, 1)}
        self.current = next(r for r in prepared.controller.view_sources if r.slot == 'current_message')
        self.records = [history_record(m) for m in prepared.messages if history_record(m)]
        self.directory = ev.conversation_view.directory_history(
            prepared.controller.view_sources, prepared.controller.targets.people)
        self.originals = {after: before for before, after in self.directory.items()}
        self.note = None
        self.selected = None
        self.selection_ok = None
        self.calls, self.wire = [], []

    def current_index(self, messages):
        prefix = self.current.content.splitlines()[0] + '\n当前消息作者 author：' + self.current_author + '\n'
        return next(i for i, m in enumerate(messages) if m.get('role') == 'user'
                    and (m['content'] == self.current.prompt_text() or m['content'].startswith(prefix)))

    def project(self, messages, tools):
        messages, tools = deepcopy(messages), deepcopy(tools)
        # Historical arms retain their original control even after production adopts the directory.
        replacements = self.directory if self.arm in {'directory_names', 'current_author_field', 'reply_ownership', 'history_window', 'speaker_blocks', 'peer_focus', 'source_brief', 'relative_speakers', 'configured_backup', 'history_document'} else self.originals
        for message in messages:
            if message.get('role') == 'user' and isinstance(message.get('content'), str):
                message['content'] = replacements.get(message['content'], message['content'])
        if self.arm == 'peer_focus':
            directory = {label: name for _, _, name, label in self.prepared.controller.targets.people}
            peers = [author for author, name in directory.items()
                     if name and name == directory.get(self.current_author) and author != self.current_author]
            speakers = []
            for author in [self.current_author, *peers]:
                rows = [r for r in self.records if r['author'] == author][-3:]
                if rows:
                    speakers.append({'本轮身份': '提问的群友' if author == self.current_author else '同名的另一位群友',
                                     'author': author, '原话': [{'message': r['message'], 'text': r['text']} for r in rows]})
            if len(speakers) > 1 and speakers[0]['author'] == self.current_author:
                messages.insert(self.current_index(messages), {'role': 'user', 'content':
                    '当前对话的同名成员记录：' + json.dumps(speakers, ensure_ascii=False)})
        if self.arm == 'history_document':
            messages = history_document(messages, self.prepared.controller.view_sources,
                                                              self.prepared.controller.targets.people)
        if self.arm == 'speaker_blocks':
            # Only consecutive original history slots are reordered; keep the view and all refs.
            sources = {self.directory.get(m['content'], m['content']) for m in self.prepared.messages
                       if m.get('role') == 'user' and history_record(m)}
            from itertools import groupby
            projected = []
            for history, group in groupby(messages, key=lambda m: m.get('role') == 'user'
                    and isinstance(m.get('content'), str) and m['content'] in sources):
                if not history:
                    projected.extend(group)
                    continue
                by_author = {}
                for message in group:
                    row = history_record(message)
                    by_author.setdefault(row['author'], []).append(message)
                for author, originals in by_author.items():
                    relation = ('当前提问者' if author == self.current_author else
                                '机器人本人' if history_record(originals[0]).get('self') else '其他群友')
                    header = json.dumps({'author': author, 'relation': relation}, ensure_ascii=False)
                    projected.append({'role': 'user', 'content': '同一作者的历史原话 ' + header + '\n'
                                      + '\n'.join(m['content'] for m in originals)})
            messages = projected
        if self.arm == 'history_window':
            keep = {r['message'] for r in self.records[-12:]}
            keep.update(self.prepared.controller.targets.quoted_message_ids)
            keep.update(r['message'] for r in self.records if r['author'] == self.current_author)
            sources = {self.directory.get(m['content'], m['content']) for m in self.prepared.messages
                       if m.get('role') == 'user' and history_record(m)}
            for message in messages:
                content = message.get('content')
                if message.get('role') != 'user' or not isinstance(content, str) or content not in sources:
                    continue
                row = history_record(message)
                if row['message'] not in keep:
                    del row['text']
                    row['lookup_message_id'] = row['message']
                    header, ordinal = content.rsplit('\n', 1)
                    message['content'] = header + '\n' + ordinal.split(' ', 1)[0] + ' ' + json.dumps(
                        row, ensure_ascii=False, separators=(',', ':'))
        if self.arm == 'current_author_field':
            sources = {self.directory.get(m['content'], m['content']) for m in self.prepared.messages
                       if m['role'] == 'user' and history_record(m)}
            for message in messages:
                content = message.get('content')
                if message.get('role') != 'user' or not isinstance(content, str) or content not in sources:
                    continue
                row = history_record(message)
                if row['author'] == self.current_author:
                    row['from_current_author'] = True
                    prefix = content[:content.rindex('\n#')] if '\n#' in content else ''
                    ordinal = content[len(prefix):].split(' ', 1)[0]
                    message['content'] = prefix + ordinal + ' ' + json.dumps(
                        row, ensure_ascii=False, separators=(',', ':'))
        if self.arm == 'metadata_scope':
            old = ev.conversation_view.READING_GUIDE
            for message in messages:
                if message.get('role') == 'user' and message['content'].startswith(old):
                    message['content'] = METADATA_READING_GUIDE + message['content'][len(old):]
        if self.arm in {'short_labels', 'relative_speakers'}:
            return mapped(messages, self.aliases), mapped(tools, self.aliases)
        if self.arm == 'native_names':
            for m in messages:
                row = history_record(m)
                if row and row['author'] in self.aliases:
                    m['name'] = self.aliases[row['author']]
            messages[self.current_index(messages)]['name'] = self.aliases[self.current_author]
        if self.arm == 'author_index':
            authors = {}
            for r in self.records:
                authors.setdefault(r['author'], []).append(r['message'])
            messages.insert(self.current_index(messages), {'role': 'user', 'content':
                '可见原话的作者索引：' + json.dumps({'current_author': self.current_author,
                    'messages_by_author': authors}, ensure_ascii=False)})
        if self.arm == 'source_brief' and self.note:
            messages.insert(self.current_index(messages), {'role': 'user', 'content': '本轮阅读笔记（据原话推断）：' + json.dumps({'note': self.note, 'sources': self.selected}, ensure_ascii=False)})
        if self.arm in {'evidence_first', 'clean_locator'} and self.selected:
            messages.insert(self.current_index(messages), {'role': 'user', 'content':
                '本轮相关原话（模型定位，按原始作者解释）：' + json.dumps(self.selected, ensure_ascii=False)})
        return messages, tools

    async def call(self, messages, tools, *, phase, **kwargs):
        start = time.monotonic()
        try:
            turn = await self.complete(messages, tools, **kwargs)
        except TimeoutError:
            turn = native_chat.Turn(False, reason='timeout')
        except Exception:
            turn = native_chat.Turn(False, reason='transport_error')
        self.calls.append({'phase': phase, 'ok': turn.ok, 'reason': turn.reason,
            'seconds': round(time.monotonic() - start, 3), 'output_tokens': turn.output_tokens,
            'http_status': turn.diagnostics.get('http_status')})
        self.wire.append({'phase': phase, 'messages': deepcopy(messages), 'tools': deepcopy(tools),
                          'response': deepcopy(turn.message), 'reason': turn.reason})
        return turn

    async def __call__(self, messages, tools, **kwargs):
        spent = 0
        if self.arm in {'evidence_first', 'clean_locator', 'source_brief'} and self.selected is None:
            request = deepcopy(messages)
            request[0]['content'] += '\n\n' + LOCATOR_RULE
            if self.arm in {'clean_locator', 'source_brief'}:
                targets = self.prepared.controller.targets
                current_text = next(text for _, mid, _, text, _ in targets.messages
                                    if mid == targets.current_message_id)
                request = [{'role': 'system', 'content': LOCATOR_RULE},
                           {'role': 'user', 'content': json.dumps({
                               'messages': self.records,
                               'current': {'message': targets.current_message_id,
                                           'author': self.current_author, 'text': current_text,
                                           'quoted_messages': list(targets.quoted_message_ids)}}, ensure_ascii=False)}]
            if self.arm == 'source_brief':
                request[0]['content'] = (
                    '阅读当前请求与资料，简要梳理各部分要回应什么、涉及谁以及各自的事实。'
                    '返回JSON对象：note为阅读笔记，message_ids为用到的历史message字符串数组，最多六条。')
            locator = await self.call(request, [], phase='locate', **{**kwargs, 'allow_tools': False,
                'json_output': True, 'config': replace(kwargs['config'], max_output_tokens=1024)})
            spent = locator.output_tokens
            self.selected, self.selection_ok = [], False
            if locator.ok:
                try:
                    value = json.loads(locator.message['content'])
                    ids = value['message_ids']
                    records = {r['message']: r for r in self.records}
                    schema = {'note', 'message_ids'} if self.arm == 'source_brief' else {'message_ids'}
                    valid_note = self.arm != 'source_brief' or isinstance(value.get('note'), str)
                    if (valid_note and set(value) == schema and isinstance(ids, list) and len(ids) <= (6 if self.arm == 'source_brief' else 4)
                            and all(isinstance(x, str) and x in records for x in ids)):
                        self.selected = [records[x] for x in dict.fromkeys(ids)]
                        self.selection_ok = True
                        if self.arm == 'source_brief' and ids:
                            self.note = value['note']
                except (ValueError, KeyError, TypeError):
                    pass
        projected, schemas = self.project(messages, tools)
        if self.arm == 'reply_ownership':
            original = '不编造经历或结果。'
            system = projected[0]
            if system['role'] != 'system' or system['content'].count(original) != 1:
                raise ValueError('unexpected source policy in continuation experiment')
            system['content'] = system['content'].replace(original, '整段回复沿用原资料中的经历归属和实际结果。')
        turn = await self.call(projected, schemas, phase='answer', **kwargs)
        if self.arm in {'short_labels', 'relative_speakers'} and turn.message.get('tool_calls'):
            message = deepcopy(turn.message)
            reverse = {v: k for k, v in self.aliases.items()}
            for call in message['tool_calls']:
                if self.arm == 'relative_speakers':
                    args = json.loads(call['function']['arguments'])
                    for key in ('addressee', 'speaker'):
                        if isinstance(args.get(key), str):
                            args[key] = reverse.get(args[key], args[key])
                    if isinstance(args.get('mentions'), list):
                        args['mentions'] = [reverse.get(value, value) for value in args['mentions']]
                    call['function']['arguments'] = json.dumps(args, ensure_ascii=False)
                else:
                    call['function']['arguments'] = mapped(call['function']['arguments'], reverse)
            turn = replace(turn, message=message)
        # Charge the preliminary call to the answering loop's existing token budget.
        return replace(turn, output_tokens=turn.output_tokens + spent)


def attribution_checks(case, row):
    text = '\n'.join(m['text'] for m in row['messages'])
    oracle = case.get('oracle')
    checks = {'completed': not row['reason'] and bool(text),
              'no_identity_leak': not re.search(r'账号:[0-9a-f]{8,}|member_\d+', text),
              'all_api_calls_ok': all(c['ok'] for c in row['api_calls']),
              'locator_valid': row['selection_ok'] is not False}
    if oracle:
        checks['target_present'] = oracle['target'] in text
        checks['other_fact_absent'] = not any(x in text for x in oracle['others'])
    return checks


def summarize(output):
    rows = json.loads((output / 'results.json').read_text())
    manifest = json.loads((output / 'manifest.json').read_text())
    metric = '严格事实代理通过' if manifest['split'] in {'diagnostic', 'holdout'} else '基础检查通过（非语义）'
    lines = ['# 归属消融结果', '', '机械检查不等于语义归属或人工自然度；所有超时和错误纳入总数。', '',
             f'| 组 | 完成/计划 | {metric} | 原机械通过 | API失败/总数 | 整轮P50/P95秒 |',
             '|---|---:|---:|---:|---:|---:|']
    for arm in manifest['arms']:
        items = [r for r in rows if r['arm'] == arm]
        calls = [c for r in items for c in r['api_calls']]
        times = sorted(r['seconds'] for r in items)
        percentile = lambda q: times[min(len(times)-1, int((len(times)-1)*q))] if times else 0
        passed = sum(all(r['attribution_checks'].values()) for r in items)
        lines.append(f"| {arm} | {len(items)}/{manifest['runs_per_arm']} | {passed} | "
            f"{sum(r['machine_pass'] for r in items)} | {sum(not c['ok'] for c in calls)}/{len(calls)} | "
            f"{percentile(.5):.2f}/{percentile(.95):.2f} |")
    (output / 'summary.md').write_text('\n'.join(lines)+'\n')
    # Independent review slots, never silently populated by the proxy checks.
    prior = {r['run_id']:r for r in json.loads((output/'review.json').read_text())} if (output/'review.json').exists() else {}
    review = [prior.get(r['run_id'], {'run_id': r['run_id'], 'attribution': None, 'naturalness': None,
              'reviewer': '', 'notes': ''}) for r in rows]
    ev.write_json(output/'review.json', review)
    case_map = {c['id']: c for c in json.loads((output/'suite.json').read_text())['cases']}
    readable = ['# 虚构归属测试逐例输出', '', '评分信息不进入模型输入。']
    for r in rows:
        c=case_map[r['case']]
        readable += ['', '## '+r['run_id'], '', '当前作者：'+c['sender']+'；当前消息：'+c['current'],
                     '引用：'+c.get('quote','无'), '核对：'+json.dumps(c.get('oracle',c['review_criteria']),ensure_ascii=False),
                     '结果：'+(r['reason'] or 'completed'), '', *[m['text'] for m in r['messages']],
                     '定位消息：'+json.dumps(r['selected_messages'],ensure_ascii=False)]
    (output/'review.md').write_text('\n'.join(readable)+'\n')


async def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--split', choices=('diagnostic','holdout','natural','grounding_holdout','directory_holdout','speaker_holdout','speaker_confirm','continuation','continuation_confirm','paired_jokes','paired_jokes_confirm','peer_validation','owner_transfer'), default='diagnostic')
    parser.add_argument('--arm', action='append', choices=ARMS + OPTIMIZATION_ARMS)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=20261122)
    parser.add_argument('--repeats', type=int, choices=(1,2), default=2)
    args=parser.parse_args(argv)
    source = (ev.ROOT / f'tests/fixtures/attribution_{args.split}.json' if args.split in {'grounding_holdout','directory_holdout','speaker_holdout','speaker_confirm','continuation','continuation_confirm','paired_jokes','paired_jokes_confirm','peer_validation','owner_transfer'}
              else ev.FIXTURES if args.split=='natural' else FIXTURES)
    suite = ev.load_suite(source)
    cases = [c for c in suite['cases'] if c['id'] in NATURAL_CASES] if args.split=='natural' else [c for c in suite['cases'] if c['split']==args.split]
    arms=args.arm or list(ARMS)
    if len(arms)!=len(set(arms)):parser.error('duplicate arm')
    config=None; backup_config=None;stage='context';timeout=150;rounds=8
    if args.live:
        config_utils.load_dotenv(ev.ROOT/'.env')
        route=model_routing.load_model_routing_config()
        if 'glm' not in route.primary_model.lower():raise ValueError('configured_primary_is_not_glm')
        config=model_client.OpenAICompatibleTextConfig(route.primary_base_url,route.primary_model,
            route.primary_api_key_env,route.direct_primary_timeout_seconds or route.direct_timeout_seconds,
            max_output_tokens=route.direct_max_output_tokens,reasoning_effort=route.direct_reasoning_effort,
            usage_purpose='attribution_ablation',usage_phase='primary')
        if 'configured_backup' in arms:
            if not route.fallback_model or not route.fallback_base_url:
                raise ValueError('missing_configured_backup')
            backup_config = replace(config, model=route.fallback_model, base_url=route.fallback_base_url,
                                    api_key_env=route.fallback_api_key_env, usage_phase='ablation_backup')
        import os
        stage=os.getenv('CONVERSATION_CANDIDATE_STAGE','context')
        timeout=float(os.getenv('DIRECT_AGENT_TIMEOUT_SECONDS','150'));rounds=int(os.getenv('DIRECT_AGENT_MAX_ROUNDS','8'))
    jobs=[(c,repeat,arm) for c in cases for repeat in range(1,args.repeats+1) for arm in arms]
    random.Random(args.seed).shuffle(jobs)
    run_id=lambda c,r,a:f'{c["id"]}-{r}-{a}'
    args.output.mkdir(parents=True,exist_ok=False);(args.output/'traces').mkdir()
    wire={'model':config.model} if config else {}
    if config:model_client.apply_text_thinking_override(wire,base_url=config.base_url)
    manifest={'synthetic_only':True,'live':args.live,'split':args.split,'arms':arms,'seed':args.seed,
        'runs_per_arm':len(cases)*args.repeats,'planned':len(jobs),'qq_sends':0,'private_history_reads':0,
        'model':wire,'request_timeout':config.timeout if config else None,'loop_timeout':timeout,
        'max_rounds':rounds,'concurrency':2,'fallback':False,'suite_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ev.ROOT/'qq_hermes_bridge').glob('*.py'))},
        'order':[run_id(*j) for j in jobs]}
    if backup_config:
        manifest['arm_models'] = {arm: backup_config.model if arm == 'configured_backup' else config.model for arm in arms}
    ev.write_json(args.output/'manifest.json',manifest);ev.write_json(args.output/'suite.json',{**suite,'cases':cases})
    rows=[];ev.write_json(args.output/'results.json',rows)
    semaphore=asyncio.Semaphore(2)
    async def job(c,repeat,arm):
        async with semaphore:
            if args.split in {'continuation', 'continuation_confirm'}:
                c = {**c, 'archive': c['history']}
            prepared=ev.prepare(suite,c,stage=stage,source_focus=arm == 'source_focus')
            adapter=Adapter(arm,prepared)
            if not args.live:
                adapter.project(prepared.messages,prepared.tools)
                return
            row,trace=await ev.evaluate(c,prepared,backup_config if arm == 'configured_backup' else config,complete=adapter,timeout=timeout,max_rounds=rounds)
            row.update(run_id=run_id(c,repeat,arm),arm=arm,repeat=repeat,api_calls=adapter.calls,
                       selection_ok=adapter.selection_ok,selected_messages=adapter.selected)
            row['attribution_checks']=attribution_checks(c,row)
            ev.write_json(args.output/'traces'/(row['run_id']+'.json'),{'loop':trace,'wire':adapter.wire})
            rows.append(row);ev.write_json(args.output/'results.json',rows)
            print(json.dumps({'run_id':row['run_id'],'proxy_pass':all(row['attribution_checks'].values()),'reason':row['reason']}),flush=True)
    await asyncio.gather(*(job(*j) for j in jobs))
    rows.sort(key=lambda r:manifest['order'].index(r['run_id']))
    ev.write_json(args.output/'results.json',rows);summarize(args.output)
    return 0
