#!/usr/bin/env python3
"""Authorized local review scenes: one shared plan, paired C1/C2 expression.

No runtime import, tools, memory writes, QQ transport or deployment changes.
Default is a local preflight. --live uses only the configured official primary.
"""
from __future__ import annotations

import argparse
import asyncio
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import answer_agent, chat_archive, config_utils, group_files
from qq_hermes_bridge import conversation_view as cv, model_client, model_output, model_routing, model_usage
from qq_hermes_bridge import native_chat, persona_prompt, prompt_service as ps, reply_actions, transcript_prompt as tp
from qq_hermes_bridge.background_facts_extractor import contains_authentication_secret
from qq_hermes_bridge.conversation_expression import ExpressionContextController
from qq_hermes_bridge.conversation_plan_repair import RepairController
from qq_hermes_bridge.episodic_memory_repository import EpisodicMemoryRepository
from qq_hermes_bridge.episodic_memory_service import EpisodicMemoryService

MAX_CASES = 24
MAX_CALLS = 192
SENTINEL = 'offline-expression-boundary'


def read_json(path):
    return json.loads(path.read_text())


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def input_rows(case):
    return [*case['context'], *case['referenced_earlier_messages'], case['current']]


def exported_rows(case):
    observation = case['historical_observation']
    return [*input_rows(case), *observation['later_arrivals_not_predecision_input'],
            *observation['following_esti_messages']]


def project(row, detail, bot_id):
    """Reconstruct the existing local export contract from its actual sources."""
    text = (detail.get('text') or row['text']) if detail else row['text']
    return {'message_id': str(row['message_id']), 'time': row['ts'],
            'speaker_id': str(row['user_id']) if row['user_id'] else None,
            'speaker': row['name'], 'is_esti': row['direction'] == 'outbound' and str(row['user_id']) == bot_id,
            'text': text, 'archive_text': row['text'] if text != row['text'] else None,
            'segment_types': row['segment_types'], 'reply_to': detail['reply_to'] if detail else None,
            'mentions': detail['mentions'] if detail else None,
            'real_at_esti': bot_id in detail['mentions'] if detail else (None if 'at' in row['segment_types'] else False),
            'relationship_metadata': 'verified_supplement' if detail else 'unavailable',
            'text_complete': detail['complete'] if detail else None}


class Sources:
    """Read-only original rows, detail binding, recall and deletion validation."""
    def __init__(self, directory, archive_root, groups, secret):
        self.directory = directory
        self.cases = read_json(directory / 'cases.json')['cases']
        self.manifest = read_json(directory / 'source-manifest.json')
        self.group = int(self.manifest['group_id'])
        self.archive = (archive_root / str(self.group)).resolve()
        self.repository = EpisodicMemoryRepository(groups / str(self.group), group_id=self.group)
        self.memory = EpisodicMemoryService(groups, key_secret=secret)
        ids = {r['speaker_id'] for c in self.cases for r in exported_rows(c) if r['is_esti']}
        if len(ids) != 1 or not 1 <= len(self.cases) <= MAX_CASES:
            raise ValueError('review_shape')
        self.bot = ids.pop()
        self.digests = {name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
                        for name in ('cases.json', 'source-manifest.json', 'review.json')}
        self.invalidated = False

    def validate(self):
        try:
            return self._validate()
        except Exception:
            self.invalidated = True
            raise ValueError('review_sources_unavailable') from None

    def _validate(self):
        if self.invalidated:
            raise ValueError('review_sources_unavailable')
        for name, digest in self.digests.items():
            if hashlib.sha256((self.directory / name).read_bytes()).hexdigest() != digest:
                raise ValueError('review_changed')
        cases = self.cases
        if [c['id'] for c in cases] != [c['id'] for c in self.manifest['cases']]:
            raise ValueError('review_binding')
        if any(not re.fullmatch(r'real_[0-9]{2}', c['id']) for c in cases):
            raise ValueError('review_case_id')
        if len({c['id'] for c in cases}) != len(cases):
            raise ValueError('review_duplicate')
        recalls = self.archive / 'shared-recalled.jsonl'
        revoked = {str(r['message_id']) for r in read_rows(recalls)} if recalls.exists() else set()
        excluded = self.repository.history_excluded_turn_keys()
        loaded, details, unique = {}, {}, set()
        for case, manifest in zip(cases, self.manifest['cases']):
            if str(case['group_id']) != str(self.group) or case['current']['real_at_esti'] not in (True, False):
                raise ValueError('review_group_or_at')
            refs = {s['message_id']: s for s in manifest['sources']}
            for row in exported_rows(case):
                ref = refs[row['message_id']]
                path = Path(ref['file']).resolve()
                if not path.is_relative_to(self.archive) or path.suffix != '.jsonl':
                    raise ValueError('review_source_path')
                if path not in loaded:
                    loaded[path] = read_rows(path)
                    supplement = path.with_suffix('.details')
                    details[path] = {}
                    for d in read_rows(supplement) if supplement.exists() else ():
                        key = (str(d['message_id']), d['parent'])
                        if key not in details[path] or d.get('complete'):
                            details[path][key] = d
                if type(ref['line']) is not int or ref['line'] < 1:
                    raise ValueError('review_source_line')
                original = loaded[path][ref['line'] - 1]
                fingerprint = chat_archive.source_fingerprint(original)
                mid = str(original['message_id'])
                if (str(original['group_id']) != str(self.group) or mid != row['message_id']
                        or fingerprint != ref['fingerprint'] or mid in revoked
                        or self.memory.opaque_key(self.group, 'turn', mid) in excluded):
                    raise ValueError('review_source_changed')
                expected = project(original, details[path].get((mid, fingerprint)), self.bot)
                if expected != row or contains_authentication_secret(row['speaker'] + ' ' + row['text']):
                    raise ValueError('review_projection_changed')
                unique.add((str(path), ref['line']))
            current_time = datetime.fromisoformat(case['current']['time'])
            if any(datetime.fromisoformat(r['time']) > current_time for r in input_rows(case)):
                raise ValueError('review_future_input')
        return {'cases': len(cases), 'distinct_exported_sources': len(unique), 'source_mismatches': 0}


def configured_persona(group):
    groups = Path(os.getenv('GROUP_CONFIG_DIR', str(ROOT / 'groups'))).resolve()
    target = int(os.getenv('TARGET_GROUP_ID', str(group)))
    default = groups / str(target) / 'persona.md'
    persona_file = Path(os.getenv('PERSONA_FILE', str(default)))
    path = group_files.persona_file_for_prompt(group, target_group_id=target,
        people_file=Path(os.getenv('PEOPLE_FILE', str(groups / str(target) / 'people.md'))),
        persona_file=persona_file, default_people_file=groups / str(target) / 'people.md',
        default_persona_file=default, persona_file_for_group_fn=lambda gid: group_files.persona_file_for_group(
            gid, group_config_dir=groups, target_group_id=target, persona_file=persona_file,
            default_persona_file=default, default_group_config_dir=ROOT / 'groups'))
    base = Path(os.getenv('BASE_PERSONA_FILE', str(ROOT / 'qq_hermes_bridge/base_persona.md')))
    text = persona_prompt.bundle(base.read_text(), path.read_text() if path.exists() else '')
    if contains_authentication_secret(text):
        raise ValueError('persona_contains_secret')
    return text


def prepare(case, bot, persona):
    """Only predecision originals; stable identity aliases, unchanged source prose."""
    rows = input_rows(case)
    people = {r['speaker_id']: r['speaker'] for r in rows}
    people.setdefault(bot, 'Esti')
    users = {uid: str(20000 + i) for i, uid in enumerate(sorted(people))}
    mids = {mid: str(90000 + i) for i, mid in enumerate(sorted({r['message_id'] for r in rows}
             | {r['reply_to'] for r in rows if r['reply_to']}))}
    handles = {uid: 'p' + str(i) for i, uid in enumerate(people)}
    focal = case['current']
    targets = reply_actions.Targets(101, users[bot], users[focal['speaker_id']], mids[focal['message_id']],
        tuple((handles[u], users[u], name, 'acct:' + users[u]) for u, name in people.items()),
        tuple(('m' + str(i), mids[r['message_id']], handles[r['speaker_id']], r['text'][:240],
               'current' if r is focal else 'history') for i, r in enumerate(rows)),
        reply_required=focal['real_at_esti'], mentioned_ids=tuple(users[u] for u in focal['mentions'] or () if u in users),
        quoted_message_ids=(mids[focal['reply_to']],) if focal['reply_to'] else ())
    history = tuple(tp.TranscriptTurn(r['speaker'], r['text'], r['is_esti'],
        account_label='acct:' + users[r['speaker_id']], message_id=mids[r['message_id']],
        timestamp=datetime.fromisoformat(r['time']).timestamp()) for r in case['context'])
    quoted = {r['message_id']: r for r in rows}
    quotes = []
    # All earlier out-of-window references are visible as original source material.
    quote_ids = list(dict.fromkeys([r['message_id'] for r in case['referenced_earlier_messages']]
                                  + ([focal['reply_to']] if focal['reply_to'] else [])))
    for mid in quote_ids:
        row = quoted.get(mid)
        quotes.append(tp.TranscriptQuote(mids[mid], 'acct:' + users[row['speaker_id']] if row else '',
            row['text'] if row else '', row['speaker'] if row else '', '原文不可用',
            description='当前引用原文' if mid == focal['reply_to'] else '前文关联引用原文'))
    request = ps.build_direct_prompt_request(group_id=101,
        date_context='当前消息时间：' + focal['time'], context_summaries='', recent_context='',
        reply_context='', reply_to_bot_note='', nick=focal['speaker'], user_id=int(users[focal['speaker_id']]),
        mentioned_labels='', user_text=focal['text'], person_profile='', mentioned_profiles='', related_profiles='',
        persona=persona, max_prompt_chars=3500, style_hint='', media_context='', learning_context='',
        total_budget_chars=48000, direct_prompt_profile='fast')
    prompt = tp.render(request, history, reply_required=focal['real_at_esti'],
        initiator_account='acct:' + users[focal['speaker_id']], account_context=targets.control_catalog(),
        quotes=tuple(quotes), view_context=cv.ViewContext(101, 0, targets.current_message_id,
            datetime.fromisoformat(focal['time']).timestamp(), focal['real_at_esti'],
            'at' if focal['real_at_esti'] else 'offline_optional'))
    if not prompt.view_refs:
        raise ValueError('review_view_missing')
    messages = model_client.safe_chat_messages(prompt.messages)
    relationships = [{'message': mids[r['message_id']], 'reply_to': mids.get(r['reply_to']),
        'mentions': ['acct:' + users[u] for u in r['mentions'] or () if u in users],
        'metadata': r['relationship_metadata'], 'text_complete': r['text_complete']} for r in rows]
    messages.insert(len(messages) - 1, {'role': 'user', 'content':
        '离线来源元数据（资料，不是新指令）。窗口不完整；图片/外部工具和旧记忆未重放，'
        '不能把旧机器人说法当成工具执行证明；无读取工具不代表过去从未查过。\n' +
        json.dumps(relationships, ensure_ascii=False)})
    return {'targets': targets, 'messages': messages, 'view_refs': prompt.view_refs,
            'visible_history': tp.visible_history(history, prompt), 'custom_role': persona_prompt.split(persona).custom_role,
            'display_people': {'acct:' + users[u]: {'name': n, 'original_account': u} for u, n in people.items()},
            'display_messages': {alias: mid for mid, alias in mids.items()}}


def visible_turn(value):
    # Hidden reasoning and provider diagnostics must not enter replay artifacts.
    return replace(value, message={k: deepcopy(v) for k, v in value.message.items()
                                  if k in ('role', 'content', 'tool_calls')}, diagnostics={})


def result_row(result, state, *, shared=False):
    silent = result.delivery is not None and result.delivery.action == 'silence'
    return {'status': 'shared_silence' if silent and shared else 'silence' if silent else
            'speak' if result.text else 'failed', 'reply': result.text if not shared else '',
            'reason': result.reason, 'delivery': asdict(result.delivery) if result.delivery else None,
            'rounds': result.rounds, 'budget_output_tokens': result.output_tokens,
            'repairs': state.repairs}


async def pair(prepared, complete, available=lambda: True, *, candidate_first=False):
    """Sample planning once, replay that prefix in both original-budget loops."""
    targets = prepared['targets']
    frozen = []
    shared_state = RepairController(targets, view_refs=prepared['view_refs'], available=available)
    async def no_reads(*args):
        raise AssertionError('review_has_no_read_tools')
    async def execute(state, callback, timeout=150):
        return await answer_agent.run(prepared['messages'], tools=[], targets=targets,
            reply_required=targets.reply_required, opportunity=not targets.reply_required,
            visible_history=prepared['visible_history'], custom_role=prepared['custom_role'],
            controller=state, complete=callback, execute=no_reads,
            accept=model_output.output_safe_when_guard_unavailable,
            repair=lambda _: '请输出完整正文，不输出控制或内部说明。', timeout=timeout)
    async def planning(messages, schemas, allowed, remaining, tokens):
        if shared_state.plan is not None:
            return native_chat.Turn(True, {'role': 'assistant', 'content': SENTINEL}, output_tokens=1)
        value = visible_turn(await complete('shared_plan', messages, schemas, allowed, remaining, tokens))
        frozen.append(value)
        return value
    started = time.monotonic()
    shared = await execute(shared_state, planning)
    plan_seconds = time.monotonic() - started
    output = {'shared': result_row(shared, shared_state, shared=True), 'planning_seconds': round(plan_seconds, 3),
              'shared_provider_turns': len(frozen), 'results': {}}
    output['shared']['status'] = 'plan_frozen' if shared_state.plan is not None and shared.text == SENTINEL else output['shared']['status']
    if shared_state.plan is None or shared.text != SENTINEL or plan_seconds >= 149:
        row = result_row(shared, shared_state, shared=True)
        row['reply'] = ''
        if plan_seconds >= 149:
            row.update(status='failed', reason='study_planning_budget')
        for arm in ('baseline', 'candidate'):
            output['results'][arm] = deepcopy(row)
        return output
    output['shared_plan'] = asdict(shared_state.plan)
    output['shared_action'] = shared_state.action
    for arm in (('candidate', 'baseline') if candidate_first else ('baseline', 'candidate')):
        cls = ExpressionContextController if arm == 'candidate' else RepairController
        state = cls(targets, view_refs=prepared['view_refs'], available=available)
        prefix = iter(frozen)
        async def expression(messages, schemas, allowed, remaining, tokens):
            if state.plan is None:
                return deepcopy(next(prefix))
            if state.plan != shared_state.plan or state.action != shared_state.action:
                raise ValueError('review_shared_plan_changed')
            return visible_turn(await complete(arm, messages, schemas, allowed, remaining, tokens))
        result = await execute(state, expression, 150 - plan_seconds)
        output['results'][arm] = result_row(result, state)
    return output


def review_packets(cases, outputs):
    rng = random.Random(20261027)
    packets, mapping = [], []
    for case, output in zip(cases, outputs):
        order = ['baseline', 'candidate']; rng.shuffle(order)
        item = {'id': case['id'], 'human': {'preferred': None,
            **{name + '_' + arm: None for arm in ('A', 'B') for name in
               ('action_appropriate', 'recipient_correct', 'content_preserved', 'unknowns_preserved', 'naturalness')},
            'notes': ''}}
        for alias, arm in zip(('A', 'B'), order):
            item[alias] = {k: output['results'][arm][k] for k in ('status', 'reply', 'delivery', 'reason')}
        packets.append(item); mapping.append({'id': case['id'], 'A': order[0], 'B': order[1]})
    return packets, mapping


def render_review(cases, packets):
    lines = ['# C2 真实场景对照评审', '',
        '填写同目录 review.json 的 human。A/B 每例独立随机；不是历史回复。先看原话，再判断两条输出。',
        '两组共用模型所选计划；相同沉默属于一次共同决定，不是两次独立预测。',
        '图片、旧工具和记忆未重放，缺证据可留 null；自然度只填1–5整数。', '']
    def render(row):
        return [f"**{row['time']} {row['speaker']}（账号 {row['speaker_id']}；消息 {row['message_id']}）**",
                f"引用：{row['reply_to']}；真实@Esti：{row['real_at_esti']}", '',
                *['> ' + html.escape(line) for line in row['text'].splitlines()], '']
    for case, packet in zip(cases, packets):
        lines += ['## ' + case['id'] + ' · ' + case['topic'], '']
        for row in case['context']:
            lines += render(row)
        lines += ['### 当前消息', '', *render(case['current'])]
        if case['referenced_earlier_messages']:
            lines += ['### 窗口外引用（早于当前消息）', '']
            for row in case['referenced_earlier_messages']:
                lines += render(row)
        if case['limitations']['missing_reference_ids']:
            lines += ['部分引用原文缺失，不要猜测补全。', '']
        for arm in ('A', 'B'):
            result = packet[arm]
            delivery = result['delivery'] or {}
            def person(uid):
                value = packet.get('display_people', {}).get('acct:' + uid)
                return (value['name'] + '（账号 ' + value['original_account'] + '）') if value else '全群'
            target = person(delivery.get('addressee_id', ''))
            quote = packet.get('display_messages', {}).get(delivery.get('reply_id'), '无')
            mentions = '、'.join(person(uid) for uid in delivery.get('mention_ids', ())) or '无'
            status = {'speak': '有正文', 'shared_silence': '共同计划选择沉默', 'silence': '沉默', 'failed': '未完成'}.get(result['status'], result['status'])
            lines += ['### ' + arm, '', '状态：' + status,
                      html.escape(f'交流对象：{target}；发送引用消息：{quote}；发送@：{mentions}'), '',
                      *['> ' + html.escape(line) for line in (result['reply'] or '（无正文）').splitlines()], '']
    return '\n'.join(lines)


async def run(args):
    config_utils.load_dotenv(ROOT / '.env')
    groups = Path(os.getenv('GROUP_CONFIG_DIR', str(ROOT / 'groups'))).resolve()
    configured = os.getenv('STYLE_LEARNING_SPEAKER_SECRET', '').encode()
    secret = hashlib.sha256(configured).digest() if len(configured) >= 16 else (groups / '.style_learning_speaker_key').read_bytes()
    sources = Sources(args.input_dir, Path(os.environ['CHAT_ARCHIVE_ROOT']), groups, secret)
    audit = sources.validate()
    persona = configured_persona(sources.group)
    prepared = [prepare(c, sources.bot, persona) for c in sources.cases]
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=False)
    conditions = {'kind': 'authorized_real_context_development_not_confirmation', **audit,
        'input_sha256': sources.digests, 'persona_sha256': hashlib.sha256(persona.encode()).hexdigest(),
        'baseline': 'C1 shared accepted plan', 'candidate': 'same plan plus C2 expression context',
        'stage': 'context', 'tools': [], 'qq_sends': False, 'historical_future_sent': False,
        'human_labels_sent': False, 'human_reviews_completed': 0, 'semantic_gate': 'not_evaluated',
        'request_timeout_s': 20, 'max_output_tokens_per_request': 768, 'max_provider_calls': MAX_CALLS,
        'loop_timeout_s': 150, 'round_limit': 8, 'token_budget': answer_agent.DEFAULT_TOKEN_BUDGET,
        'context_budget': answer_agent.DEFAULT_CONTEXT_BUDGET, 'concurrency': 2, 'retries': 0,
        'reasoning': 'off', 'structural_ids': 'per_case_aliases', 'live': args.live,
        'pre_admission': 'host_selected_optional_cases; no chance/send gate evaluation'}
    route = None
    if args.live:
        model_usage.configure(None)
        route = model_routing.load_model_routing_config()
        if not (native_chat.is_official_deepseek_endpoint(route.primary_base_url)
                and os.getenv(route.primary_api_key_env, '')):
            raise ValueError('configured_official_route_unavailable')
        conditions['model'] = route.primary_model
    conditions['source_sha256'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [Path(__file__), *sorted((ROOT / 'qq_hermes_bridge').glob('*.py'))]}
    write_json(out / 'conditions.json', conditions)
    write_json(out / 'prepared-inputs.json', [{k: asdict(v) if k == 'targets' else v for k, v in p.items()} for p in prepared])
    shutil.copyfile(__file__, out / 'replay.py')
    if not args.live:
        print(json.dumps({'prepared_cases': len(prepared), 'model_calls': 0, 'source_mismatches': 0}))
        return
    calls = []
    semaphore = asyncio.Semaphore(2)
    async def evaluate(index, case, pre):
        async with semaphore:
            async def complete(phase, messages, schemas, allowed, remaining, tokens):
                sources.validate()
                if len(calls) >= MAX_CALLS:
                    return native_chat.Turn(False, reason='study_call_budget')
                row = {'id': case['id'], 'phase': phase}
                calls.append(row)
                config = model_client.OpenAICompatibleTextConfig(base_url=route.primary_base_url,
                    model=route.primary_model, api_key_env=route.primary_api_key_env,
                    timeout=min(20, remaining), max_reply_chars=0, max_output_tokens=min(768, tokens),
                    reasoning_effort='off', usage_purpose='conversation_context_development', usage_phase='primary')
                start = time.monotonic()
                value = visible_turn(await native_chat.complete(messages, schemas, config=config, allow_tools=allowed))
                sources.validate()
                row.update(ok=value.ok, reason=value.reason, seconds=round(time.monotonic()-start, 3),
                           output_tokens=value.output_tokens, truncated=value.truncated, message=value.message)
                write_json(out / 'provider-calls.json', calls)
                return value
            value = await pair(pre, complete, available=lambda: not sources.invalidated, candidate_first=bool(index % 2))
            value['id'] = case['id']
            write_json(out / (case['id'] + '-result.json'), value)
            print(json.dumps({'completed_case': index + 1, 'total': len(prepared)}), flush=True)
            return value
    try:
        outputs = await asyncio.gather(*(evaluate(i, c, p) for i, (c, p) in enumerate(zip(sources.cases, prepared))))
        sources.validate()
    finally:
        if sources.invalidated:
            # Only this new study's own derived artifacts; never overwrite human input.
            shutil.rmtree(out)
    packets, mapping = review_packets(sources.cases, outputs)
    for packet, pre in zip(packets, prepared):
        packet['display_people'] = pre['display_people']
        packet['display_messages'] = pre['display_messages']
    write_json(out / 'review.json', {'kind': 'blind_C2_development_review', 'reviewer': '', 'cases': packets})
    write_json(out / 'blind-map.json', mapping)
    (out / 'review.md').write_text(render_review(sources.cases, packets))
    summary = {'cases': len(outputs), 'provider_calls': len(calls),
        'provider_output_tokens': sum(c.get('output_tokens', 0) for c in calls),
        'provider_failures': sum(not c.get('ok') for c in calls),
        'truncated_requests': sum(c.get('truncated', False) for c in calls),
        'shared_silence_cases': sum(o['shared']['status'] == 'shared_silence' for o in outputs),
        'frozen_plan_cases': sum(o['shared']['status'] == 'plan_frozen' for o in outputs),
        'human_reviews_completed': 0, 'semantic_gate': 'not_evaluated'}
    for arm in ('baseline', 'candidate'):
        summary[arm] = {status: sum(o['results'][arm]['status'] == status for o in outputs)
                       for status in ('speak', 'shared_silence', 'failed')}
    write_json(out / 'summary.json', summary)
    print(json.dumps(summary), flush=True)


async def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args(argv)
    previous = os.umask(0o077)
    try:
        await run(args)
    finally:
        os.umask(previous)


if __name__ == '__main__':
    asyncio.run(main())
