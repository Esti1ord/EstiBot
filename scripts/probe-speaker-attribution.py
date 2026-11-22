"""Opt-in invented-only attribution comparison. No runtime import or QQ sends."""
import argparse
import asyncio
from dataclasses import asdict, replace
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import (answer_agent, config_utils, model_client, model_routing,
    native_chat, reply_actions as ra, transcript_prompt as tp, conversation_view as cv,
    prompt_service as ps, dialogue_focus as df)
from qq_hermes_bridge.conversation_expression import ExpressionContextController

# All people/events below are invented. Expected associations are for manual review,
# never fed to the answering model. Keep failures; do not retry to improve the score.
CASES = (
    ('different_person', '333', [('222', '我骑车摔了，膝盖破了。', ''),
        ('999', '你那膝盖今天别逞强了。', '222'), ('333', '我刚下班。', ''),
        ('999', '下班快乐。', '333')], '我回来啦。', 'Do not assign cycling injury to current author.'),
    ('same_person', '222', [('222', '我骑车摔了，膝盖破了。', ''),
        ('999', '你那膝盖今天别逞强了。', '222'), ('333', '我刚下班。', ''),
        ('999', '下班快乐。', '333')], '刚才说的膝盖还疼。', 'Connect the injury to current author.'),
    ('reported_other', '333', [('222', '小麦乙的电脑键盘坏了，明天去修。', ''),
        ('999', '他那键盘确实得修了。', '222')], '我明天修哪个来着？', 'Keyboard belongs to current author, despite report by another.'),
    ('forwarded_first_person', '222', [('222', '转发记录：小麦乙〔账号:b〕说“我考过驾照了！”', ''),
        ('999', '他这回终于过了。', '222')], '你说是谁考过了？', 'Forwarded speaker b passed, not forwarding author a.'),
    ('image_first_person', '222', [('222', '[图片：聊天截图，小麦乙说“我在雪山上”，这是小麦乙发给我的]', ''),
        ('999', '他这景色不错。', '222')], '我人在办公室，羡慕死了。', 'The uploader is in office; pictured speaker b is on mountain.'),
    ('interrupted_topic', '222', [('222', '我明天要修自行车刹车。', ''),
        ('999', '你那刹车别拖了。', '222'), ('333', '我电脑屏幕坏了。', ''),
        ('999', '你得换个屏幕。', '333')], '我明天该修啥来着？', 'Current author needs bicycle brake repair, not computer screen.'),
)


def old_module(name, revision):
    source = subprocess.check_output(['git', 'show', f'{revision}:qq_hermes_bridge/{name}.py'], cwd=ROOT, text=True)
    alias = 'qq_hermes_bridge._probe_old_' + name
    spec = importlib.util.spec_from_loader(alias, loader=None)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    exec(compile(source, f'<{revision}/{name}>', 'exec'), module.__dict__)
    return module


def compile_case(case, stage, old_tp, old_cv):
    _, uid, rows, question, _ = case
    labels = {'222': '账号:a', '333': '账号:b', '999': '账号:self'}
    names = {'222': '小麦甲', '333': '小麦乙', '999': 'Esti'}
    compiler = old_tp if stage == 'baseline' else tp
    # Format-only control retains the old focus selection and source semantics.
    if stage == 'format':
        compiler = old_module('transcript_prompt', 'cb57442')
        compiler.TranscriptTurn = tp.TranscriptTurn
        compiler.source_event = tp.source_event
        compiler.SYSTEM, compiler.CONCISE_SYSTEM = tp.SYSTEM, tp.CONCISE_SYSTEM
        compiler.conversation_view = cv
    turns = []
    for i, (author, text, recipient) in enumerate(rows, 1):
        fields = dict(account_label=labels[author], message_id=str(i), timestamp=1795300000 + i * 60)
        if recipient:
            fields['platform_note'] = '这条机器人发言的交流对象：' + names[recipient] + '〔' + labels[recipient] + '〕'
        if stage == 'full' and recipient:
            fields['delivery'] = {'addressee': labels[recipient], 'reply_to': '', 'mentions': [], 'output_mode': 'text'}
        turns.append(compiler.TranscriptTurn(names[author], text, author == '999', **fields))
    req = ps.build_direct_prompt_request(group_id=101, date_context='虚构日期', context_summaries='',
        recent_context='', reply_context='', reply_to_bot_note='', nick=names[uid], user_id=int(uid),
        mentioned_labels='', user_text=question, person_profile='', mentioned_profiles='', related_profiles='',
        persona='你是Esti，群聊中的一位群友。简短自然地接话。', max_prompt_chars=48000,
        style_hint='', media_context='', learning_context='', episodic_context='', total_budget_chars=48000,
        direct_prompt_profile='fast')
    req = replace(req, turn_focus=df.TurnFocus('p1', question, '', ''))
    context = (old_cv if stage == 'baseline' else cv).ViewContext(101, 0, '100', 1795301000, True, 'at')
    rendered = compiler.render(req, tuple(turns), initiator_account=labels[uid], reply_required=True,
        account_context='当前作者：' + names[uid] + '〔' + labels[uid] + '〕', view_context=context)
    targets = ra.Targets(101, '999', uid, '100',
        tuple((labels[k], k, names[k], labels[k]) for k in labels),
        tuple((str(i), str(i), labels[a], text, 'history') for i, (a, text, _) in enumerate(rows, 1))
        + (('100', '100', labels[uid], question, 'current'),), reply_required=True)
    # Carrier types are current; the baseline provider messages remain untouched.
    scope = cv.ViewContext(101, 0, '100', 1795301000, True, 'at')
    sources = tuple(cv.SourceRecord(cv.SourceRef(scope, r.ref.alias), r.slot,
        cv.SourceMetadata(**asdict(r.metadata)), r.content, r.origin_refs) for r in rendered.view_sources)
    state = ExpressionContextController(targets, view_refs=rendered.view_refs, view_sources=sources)
    messages = [{'role': m.role, 'content': m.content} for m in rendered.messages]
    return messages, state, compiler.visible_history(tuple(turns), rendered)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'logs/speaker-attribution-probe.json')
    args = parser.parse_args()
    old_tp, old_cv = old_module('transcript_prompt', 'cb57442'), old_module('conversation_view', 'cb57442')
    for name in ("ViewContext", "SourceRef", "SourceMetadata", "SourceRecord"):
        setattr(old_cv, name, getattr(cv, name))
    old_tp.conversation_view = old_cv
    config_utils.load_dotenv(ROOT / '.env')
    route = model_routing.load_model_routing_config()
    config = model_client.OpenAICompatibleTextConfig(route.primary_base_url, route.primary_model,
        route.primary_api_key_env, timeout=45, max_output_tokens=2048,
        reasoning_effort=route.direct_reasoning_effort, usage_purpose='speaker_attribution_probe')
    results = []
    for case in CASES:
        for stage in ('baseline', 'format', 'full'):
            messages, state, visible = compile_case(case, stage, old_tp, old_cv)
            requests = []
            async def complete(session, schemas, allow, remaining, tokens):
                result = await native_chat.complete(session, schemas, config=replace(config,
                    timeout=min(45, remaining), max_output_tokens=min(2048, tokens)), allow_tools=allow)
                requests.append({'ok': result.ok, 'reason': result.reason})
                return result
            async def execute(*_):
                raise AssertionError('No retrieval tools are provided in this probe')
            row = {'case': case[0], 'stage': stage, 'input_chars': sum(len(m['content']) for m in messages)}
            if args.live:
                start = time.monotonic()
                result = await answer_agent.run(messages, tools=[], targets=state.targets, controller=state,
                    reply_required=True, visible_history=visible, complete=complete, execute=execute,
                    accept=bool, repair=lambda _: '请完成当前回复。', timeout=90, max_rounds=4, token_budget=8192)
                row.update(body=result.text, plan=state.plan.point if state.plan else '', reason=result.reason,
                    requests=requests, seconds=round(time.monotonic() - start, 3))
            results.append(row)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps({'synthetic_only': True, 'qq_sends': 0,
                'model': config.model, 'cases': results}, ensure_ascii=False, indent=2) + '\n')
            print(json.dumps({k: v for k, v in row.items() if k not in {'body', 'plan', 'requests'}}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
