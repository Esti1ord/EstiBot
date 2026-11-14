"""Opt-in synthetic model probe; all QQ sends and history reads are local stubs."""
import argparse
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import answer_agent, config_utils, model_client, model_routing, native_chat, reply_actions, text_sending
from qq_hermes_bridge.conversation_expression import ExpressionContextController

CASES = (
    ('ordinary', '晚上好呀。', '', 1, 1),
    ('continued_lookup', '先告诉我这台电脑看论文够不够，再查群里记过的保修截止日，查到后另外发一条。',
     '虚构资料：这台电脑是正常工作的轻薄本，可以正常阅读PDF。保修日期需要查询群内记录。', 2, 2),
    ('clarification', '你帮我算算每个月要存多少吧。',
     '没有提供储蓄目标金额或截止日期，群友需要补充后才能计算。', 1, 1),
)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--phase', choices=('primary', 'fallback'), default='primary')
    parser.add_argument('--output', type=Path, default=ROOT / 'logs/text-send-probe.json')
    args = parser.parse_args()
    if not args.live:
        print(json.dumps({'cases': [c[0] for c in CASES], 'provider_calls': 0, 'qq_sends': 0}))
        return 0
    config_utils.load_dotenv(ROOT / '.env')
    route = model_routing.load_model_routing_config()
    config = model_client.OpenAICompatibleTextConfig(
        getattr(route, args.phase + '_base_url'), getattr(route, args.phase + '_model'),
        getattr(route, args.phase + '_api_key_env'), timeout=45, max_output_tokens=4096,
        reasoning_effort=route.direct_reasoning_effort, usage_purpose='text_send_probe', usage_phase=args.phase)
    results = []
    for key, question, material, minimum, maximum in CASES:
        targets = reply_actions.Targets(101, '999', '222', '200',
            (('p1', '222', '群友甲', 'acct:222'), ('p2', '999', 'Esti', 'acct:999')),
            (('m0', '200', 'p1', question, 'current'),), reply_required=True)
        controller = ExpressionContextController(targets)
        calls, reads, requests = [], [], []
        async def deliver(generated, research):
            calls.append(generated['reply'])
            return {'replied': True, '_text_receipt': {'message_id': str(len(calls)), 'text': calls[-1]}}
        state = text_sending.TextTurn(deliver, lambda: True)
        async def send(candidate, timeout):
            return await state.send({'reply': candidate.text}, {}, timeout)
        async def complete(messages, schemas, allow, remaining, tokens):
            result = await native_chat.complete(messages, schemas, config=replace(config,
                timeout=min(45, remaining), max_output_tokens=min(4096, tokens)), allow_tools=allow)
            requests.append({'ok': result.ok, 'reason': result.reason,
                'tools': [c['function']['name'] for c in result.message.get('tool_calls', [])] if result.message else []})
            return result
        async def execute(name, values, timeout):
            reads.append(name)
            return '虚构群内原始记录：保修截止日期为2030年1月1日。'
        started = time.monotonic()
        result = await answer_agent.run([
            {'role': 'system', 'content': '你是群聊机器人 Esti，简短自然地回应当前群友。'},
            {'role': 'user', 'content': '虚构资料：' + (material or '没有其他材料。')},
            {'role': 'user', 'content': question}],
            tools=[t for t in answer_agent.TOOLS if t['function']['name'] == 'query_history'],
            targets=targets, controller=controller, reply_required=True,
            complete=complete, execute=execute, accept=bool, repair=lambda _: '请根据已有资料回应。',
            text_turn=state, send_text=send, timeout=90, max_rounds=8, token_budget=16000)
        if result.text and not state.closed:
            if not state.duplicate(result.text):
                await state.send({'reply': result.text}, {})
        row = {'case': key, 'passed': minimum <= len(calls) <= maximum and not state.uncertain,
               'messages': calls, 'reads': reads, 'requests': requests,
               'reason': result.reason, 'rounds': result.rounds,
               'seconds': round(time.monotonic() - started, 3)}
        if key == 'continued_lookup':
            row['passed'] = row['passed'] and bool(reads) and any('send_text' in r['tools'] for r in requests)
        results.append(row)
        print(json.dumps({k: v for k, v in row.items() if k not in {'messages', 'requests'}}, ensure_ascii=False), flush=True)
    report = {'synthetic_only': True, 'phase': args.phase, 'model': config.model,
              'qq_sends': 0, 'external_history_reads': 0, 'cases': results,
              'limitation': 'Small protocol smoke; not human naturalness acceptance or production reliability.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return 0 if all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
