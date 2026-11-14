"""Opt-in provider probe with invented input and simulated feature sends only."""
import argparse
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qq_hermes_bridge import action_tools, answer_agent, config_utils, model_client, model_routing, native_chat, reply_actions, text_sending
from qq_hermes_bridge.conversation_expression import ExpressionContextController

CASES = (
    ('ordinary', 'Esti，晚上好。', None),
    ('status', 'Esti，现在接的是什么模型，能正常用吗？', 'stat'),
    ('fortune', 'Esti，帮我抽一下今天的人品。', 'jrrp'),
    ('drawing', 'Esti，画一只趴在月亮上的小猫。', 'draw'),
    ('daily', 'Esti，做一张今天的群聊日报给我看看。', 'daily_report'),
)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.live:
        print(json.dumps({'cases': [c[0] for c in CASES], 'provider_calls': 0, 'qq_sends': 0}))
        return 0
    config_utils.load_dotenv(ROOT / '.env')
    route = model_routing.load_model_routing_config()
    config = model_client.OpenAICompatibleTextConfig(route.primary_base_url, route.primary_model,
        route.primary_api_key_env, timeout=45, max_output_tokens=4096,
        reasoning_effort=route.direct_reasoning_effort, usage_purpose='action_tools_probe', usage_phase='primary')
    results = []
    for key, question, expected in CASES:
        targets = reply_actions.Targets(101, '999', '222', '200',
            (('p1', '222', '群友甲', 'acct:222'), ('p2', '999', 'Esti', 'acct:999')),
            (('m0', '200', 'p1', question, 'current'),), reply_required=True)
        state = action_tools.Outputs()
        selected, requests = [], []
        async def complete(messages, schemas, allow, remaining, tokens):
            result = await native_chat.complete(messages, schemas, config=replace(config,
                timeout=min(45, remaining), max_output_tokens=min(4096, tokens)), allow_tools=allow)
            requests.append({'ok': result.ok, 'reason': result.reason,
                'tools': [c['function']['name'] for c in result.message.get('tool_calls', [])] if result.message else []})
            return result
        async def execute(name, values, timeout):
            selected.append(name)
            if name == 'sticker_catalog':
                return '{"characters":[{"character":1,"name":"初音未来","actions":13}]}'
            body = {'stat': '当前状态：主模型synthetic-model，近期可用。',
                    'jrrp': '今日人品：82分。'}.get(name, '任务收到，正在制作。')
            state.external.append(text_sending.ExternalReceipt(str(len(selected)), body))
            return json.dumps({'status': 'sent', 'message_id': str(len(selected)), 'text': body}, ensure_ascii=False)
        started = time.monotonic()
        result = await answer_agent.run([
            {'role': 'system', 'content': '你是群聊机器人Esti，简短自然地回应当前向你的请求。'},
            {'role': 'user', 'content': question}],
            tools=[answer_agent.DRAW_TOOL, answer_agent.SPEAK_TOOL,
                   *[t for t in action_tools.TOOLS if t['function']['name'] != 'moderate_user']],
            targets=targets, controller=ExpressionContextController(targets), reply_required=True,
            complete=complete, execute=execute, accept=bool, repair=lambda _: '请按已有资料回应。',
            action_outputs=state, timeout=90, max_rounds=8, token_budget=16000)
        row = {'case': key, 'selected': selected, 'requests': requests, 'final_text': result.text,
               'completed': result.completed, 'seconds': round(time.monotonic() - started, 3),
               'passed': (selected == [expected] and result.completed and not result.text) if expected
                         else not selected and bool(result.text)}
        results.append(row)
        print(json.dumps({k: v for k,v in row.items() if k not in {'requests','final_text'}}, ensure_ascii=False), flush=True)
    args.output.write_text(json.dumps({'synthetic_only': True, 'qq_sends': 0, 'private_history_reads': 0,
        'model': config.model, 'cases': results, 'limitation': 'Small protocol smoke, not human quality acceptance.'}, ensure_ascii=False, indent=2)+'\n')
    return 0 if all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
