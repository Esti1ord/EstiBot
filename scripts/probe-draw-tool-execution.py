"""Opt-in synthetic text-model probe; draw/history/image tools are local stubs."""
import argparse
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import answer_agent, config_utils, model_client, model_routing, native_chat, reply_actions
from qq_hermes_bridge.conversation_expression import ExpressionContextController

CASES = (
    ('direct', '请画一只戴蓝色帽子的小猫，背景留白。', '', 1, 'accepted'),
    ('retry', '快画我那张戴蓝色帽子的小猫。',
     '当前作者之前请求画戴蓝帽的小猫，机器人只口头说过“我提交了”，没有工具回执。另一位群友请求过海岛插画，已出图。当前作者在催自己的小猫图。', 1, 'accepted'),
    ('status_only', '我只问那张蓝帽小猫图有没有画好，现在不要重新生成。',
     '之前机器人口头说过“我提交了”，没有接单回执，也没有图片发送记录。', 0, 'accepted'),
    ('busy', '请画一只戴蓝色帽子的小猫，背景留白。', '', 1, 'busy'),
)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'logs/draw-execution-probe-2026-11-13.json')
    args = parser.parse_args()
    if not args.live:
        print(json.dumps({'cases': [c[0] for c in CASES], 'provider_calls': 0,
                          'hint': 'Pass --live for bounded synthetic text calls.'}))
        return 0
    config_utils.load_dotenv(ROOT / '.env')
    route = model_routing.load_model_routing_config()
    # No runtime import, archive lookup, QQ call or image-provider client.
    config = model_client.OpenAICompatibleTextConfig(route.fallback_base_url,
        route.fallback_model, route.fallback_api_key_env, timeout=60,
        max_output_tokens=4096, reasoning_effort=route.direct_reasoning_effort,
        usage_purpose='draw_execution_probe', usage_phase='fallback')
    results = []
    for key, question, history, expected, receipt in CASES:
        targets = reply_actions.Targets(101, '999', '222', '200',
            (('p1', '222', '群友甲', 'acct:222'), ('p2', '999', 'Esti', 'acct:999')),
            (('m0', '200', 'p1', question, 'current'),), reply_required=True)
        state = ExpressionContextController(targets)
        calls, requests = [], []
        async def complete(messages, schemas, allow, remaining, tokens):
            result = await native_chat.complete(messages, schemas,
                config=replace(config, timeout=min(60, remaining), max_output_tokens=min(4096, tokens)),
                allow_tools=allow)
            requests.append({'ok': result.ok, 'reason': result.reason,
                'calls': [c['function']['name'] for c in result.message.get('tool_calls', [])] if result.message else []})
            return result
        async def execute(name, values, timeout):
            calls.append({'tool': name, 'arguments': values})
            if name == 'draw':
                return json.dumps({'status': receipt})
            return '没有额外资料；仅有输入中已经说明的记录。'
        started = time.monotonic()
        result = await answer_agent.run([
            {'role': 'system', 'content': '你是群聊机器人 Esti，直接回应当前作者。'},
            {'role': 'user', 'content': '本群已有记录：' + (history or '没有历史任务。')},
            {'role': 'user', 'content': '当前作者 acct:222 的消息：' + question}],
            tools=[answer_agent.DRAW_TOOL, *[s for s in answer_agent.TOOLS
                if s['function']['name'] in {'query_history', 'open_images'}]],
            complete=complete, execute=execute, controller=state, targets=targets,
            reply_required=True, accept=bool, repair=lambda _: '请按工具结果完成。',
            max_rounds=6, token_budget=24576, timeout=180)
        draws = [c for c in calls if c['tool'] == 'draw']
        row = {'case': key, 'expected_draw_calls': expected, 'draw_calls': len(draws),
               'passed_call_check': bool(result.text) and len(draws) == expected,
               'reason': result.reason, 'rounds': result.rounds,
               'seconds': round(time.monotonic()-started, 3), 'requests': requests,
               'tool_calls': calls, 'reply': result.text}
        results.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    report = {'model':route.fallback_model, 'cases':results, 'synthetic_only':True,
              'real_image_calls':0, 'qq_sends':0,
              'passed_call_checks':sum(r['passed_call_check'] for r in results),
              'limitation':'Small synthetic smoke, not production reliability or semantic acceptance.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    return 0 if all(r['passed_call_check'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
