"""Independent synthetic day probe; no runtime imports, real tools, or QQ sends."""
from __future__ import annotations

import argparse
from collections import Counter
import asyncio
from dataclasses import replace
from datetime import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import time
from zoneinfo import ZoneInfo

from . import action_tools, config_utils, model_client, model_routing, model_usage, native_chat

MODELS = (
    'ShanghaiTech/GLM-5.3-Flash', 'ShanghaiTech/DeepSeek-V4.1-Flash',
    'ShanghaiTech/Kimi-K3.1-Pro', 'ShanghaiTech/Qwen3.8-Flash-Next-FP8',
)
CASES = ('attribution', 'arithmetic', 'long_context', 'tool_roundtrip')
ZONE = ZoneInfo('Asia/Shanghai')
ROOT = Path(__file__).resolve().parents[1]


def fixture(case: str, slot: int) -> tuple[list[dict], list[dict], object]:
    system = '所有内容都是虚构的测试资料。根据当前请求回答，不添加未提供的信息。'
    if case == 'attribution':
        user = ('小林给小舟发了一句“你别插嘴”。随后小舟向 Esti 转述：'
                '“小林刚给我发了这句话，你觉得是什么意思？”\n'
                '只输出 JSON，字段为 当前说话者、当前接收者、引文说话者、引文接收者。')
        expected = {'当前说话者': '小舟', '当前接收者': 'Esti', '引文说话者': '小林', '引文接收者': '小舟'}
    elif case == 'arithmetic':
        count = 17 + slot % 7
        user = (f'买了{count}件商品，每件3.75元，付100元。只输出 JSON，'
                '字段 total 和 change，数值单位元，不含其他字段。')
        expected = {'total': count * 3.75, 'change': 100 - count * 3.75}
    elif case == 'long_context':
        minute = 30 + slot % 25
        expected = {'station': '蓝鹭站', 'time': f'14:{minute:02d}', 'owner': '小禾'}
        lines = [f'资料{i:03d}：虚构站点{i:03d}记录纸鹤、玻璃瓶、彩色卡片和木质盒子。'
                 '这些物品只是背景资料，不涉及蓝鹭站的负责人或集合安排。' for i in range(400)]
        lines.insert(30, '旧安排：蓝鹭站由小柏负责，原定09:15集合。')
        lines.insert(310, f'最终更新：蓝鹭站负责人改为小禾，集合时间改为14:{minute:02d}。旧安排作废。')
        user = '\n'.join(lines) + '\n只输出蓝鹭站最终安排的 JSON，字段 station、time、owner，不含其他字段。'
    elif case == 'tool_roundtrip':
        user, expected = '请调用工具查询机器人的当前状态。', f'probe-model-{slot}'
    else:
        raise ValueError('unknown_case')
    tools = action_tools.TOOLS if case == 'tool_roundtrip' else []
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}], tools, expected


def order(models: list[str], slot: int):
    """Counterbalance within each workload, not all workloads on one model first."""
    cases = CASES[slot % len(CASES):] + CASES[:slot % len(CASES)]
    for case in cases:
        n = (slot + CASES.index(case)) % len(models)
        for model in models[n:] + models[:n]:
            yield case, model


def json_matches(turn: native_chat.Turn, expected: object) -> bool:
    if not turn.ok or turn.truncated or turn.message.get('tool_calls'):
        return False
    try:
        return json.loads(turn.message.get('content', '')) == expected
    except (ValueError, TypeError):
        return False


async def trial(case, slot, config, *, fast_seconds=17, deadline=float('inf'),
                gap_seconds=2, complete=native_chat.complete):
    messages, schemas, expected = fixture(case, slot)
    calls, answers = [], []
    started = time.monotonic()

    async def invoke(allow=True):
        # Separate request budget matches production; a tool workflow has two calls.
        remaining = min(config.timeout, deadline - time.time())
        if remaining <= 0:
            return native_chat.Turn(False, reason='window_ended')
        stamp = time.time()
        begin = time.monotonic()
        result = await complete(messages, schemas, config=replace(config, timeout=remaining), allow_tools=allow)
        elapsed = time.monotonic() - begin
        d = result.diagnostics
        row = {'started_at': stamp, 'seconds': round(elapsed, 4), 'ok': result.ok,
               'truncated': result.truncated, 'reason': result.reason,
               'http_status': d.get('http_status'), 'error_type': d.get('error_type'),
               **model_usage.normalize_usage({'usage': {k: d[k] for k in (
                   'prompt_tokens', 'completion_tokens', 'total_tokens', 'reasoning_tokens') if k in d}})}
        # Native parser already normalizes cache usage; preserve those counters.
        row.update({k: d[k] for k in model_usage.TOKEN_FIELDS if k in d})
        calls.append(row)
        answers.append({'text': result.message.get('content', '')[:2000],
                        'tools': [c['function']['name'] for c in result.message.get('tool_calls', [])]})
        return result

    first = await invoke()
    if case != 'tool_roundtrip':
        passed, check = json_matches(first, expected), 'exact_json'
    else:
        selected = first.message.get('tool_calls', [])
        passed, check = False, 'tool_selection'
        try:
            valid = (first.ok and not first.truncated and len(selected) == 1
                     and selected[0]['function']['name'] == 'stat'
                     and json.loads(selected[0]['function']['arguments']) == {})
        except (ValueError, KeyError, TypeError):
            valid = False
        if valid:
            messages.extend([first.message, {'role': 'tool', 'tool_call_id': selected[0]['id'],
                'content': json.dumps({'status': 'ok', 'text': f'虚构状态：主模型 {expected}，上次成功。'}, ensure_ascii=False)},
                {'role': 'user', 'content': '仅回复状态中的模型名，不添加其他文字。'}])
            await asyncio.sleep(min(gap_seconds, max(0, deadline - time.time())))
            last = await invoke(False)
            passed = (last.ok and not last.truncated and not last.message.get('tool_calls')
                      and last.message.get('content', '').strip() == expected)
            check = 'tool_continuation'
    return {'calls': calls, 'task_passed': passed, 'check': check,
            'transport_ok': bool(calls) and all(c['ok'] for c in calls),
            'within_primary_budget': passed and bool(calls) and all(c['seconds'] <= fast_seconds for c in calls),
            'seconds': round(time.monotonic() - started, 4)}, answers


def append(path: Path, value: dict):
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(value, ensure_ascii=False) + '\n')
        f.flush()
        os.fsync(f.fileno())


def events(path: Path) -> list[dict]:
    if not path.exists():
        return []
    # A crash can tear the last append; earlier complete lines remain evidence.
    lines = path.read_text().splitlines()
    out = []
    for i, line in enumerate(lines):
        try:
            out.append(json.loads(line))
        except ValueError:
            if i != len(lines) - 1:
                raise
    return out


def identity(row):
    return row['slot'], row['case'], row['model']


def observed(rows):
    started = {identity(r): r for r in rows if r['event'] == 'started'}
    done = {identity(r): r for r in rows if r['event'] == 'result'}
    # An interrupted reserved trial is retained as a failure, never retried.
    return list(done.values()) + [{**r, 'calls': [], 'task_passed': False,
        'transport_ok': False, 'within_primary_budget': False, 'unfinished': True}
        for key, r in started.items() if key not in done]


def summarize(rows):
    calls = [c for r in rows for c in r['calls']]
    good = sorted(c['seconds'] for c in calls if c['ok'] and not c['truncated'])
    n = len(rows)
    return {'trials': n, 'unfinished': sum(r.get('unfinished', False) for r in rows),
            'task_passes': sum(r['task_passed'] for r in rows),
            'task_pass_rate': sum(r['task_passed'] for r in rows) / n if n else None,
            'usable_at_17s_rate': sum(r['within_primary_budget'] for r in rows) / n if n else None,
            'calls': len(calls), 'valid_calls': sum(c['ok'] and not c['truncated'] for c in calls),
            'call_success_rate': sum(c['ok'] and not c['truncated'] for c in calls) / len(calls) if calls else None,
            'successful_call_p50_seconds': statistics.median(good) if good else None,
            'successful_call_p95_seconds': good[math.ceil(len(good) * .95) - 1] if good else None,
            'timeouts': sum(c['reason'] == 'timeout' for c in calls),
            'http_errors': sum(c['reason'] == 'http_status' for c in calls),
            'failure_reasons': dict(Counter(c['reason'] or 'truncated' for c in calls if not c['ok'] or c['truncated'])),
            'unknown_usage_calls': sum('prompt_tokens' not in c for c in calls),
            'prompt_tokens': sum(c.get('prompt_tokens', 0) for c in calls),
            'completion_tokens': sum(c.get('completion_tokens', 0) for c in calls),
            'cached_input_tokens': sum(c.get('cached_input_tokens', 0) for c in calls)}


def report(plan, rows, *, now=None):
    now = time.time() if now is None else now
    data = observed(rows)
    models = {}
    expected = plan['rounds'] * len(CASES)
    for model in plan['models']:
        subset = [r for r in data if r['model'] == model]
        models[model] = {**summarize(subset), 'planned_trials': expected,
            'coverage': len(subset) / expected,
            'by_case': {case: summarize([r for r in subset if r['case'] == case]) for case in CASES},
            'by_hour': {str(hour): summarize([r for r in subset if datetime.fromtimestamp(
                plan['started_at'] + r['slot'] * plan['interval_seconds'], ZONE).hour == hour]) for hour in range(24)}}
    coverage = len(data) / (expected * len(models))
    state = 'running' if now < plan['ends_at'] else 'complete' if coverage == 1 and not any(r.get('unfinished') for r in data) else 'incomplete'
    ranking = sorted(models, key=lambda m: (-(models[m]['usable_at_17s_rate'] or 0),
        -(models[m]['task_pass_rate'] or 0), -(models[m]['call_success_rate'] or 0),
        models[m]['successful_call_p95_seconds'] or float('inf')))
    return {'status': state, 'coverage': coverage, 'started_at': plan['started_at'],
            'ends_at': plan['ends_at'], 'generated_at': now, 'models': models,
            'provisional_order': ranking, 'qq_sends': 0, 'production_ledger_writes': 0,
            'limitations': 'Synthetic objective checks only; incomplete coverage is not full-day evidence. '
                            '17s is per HTTP call, including each tool continuation, not the whole workflow. '
                            'Success-only latency excludes failures; read it alongside success/coverage rates. '
                            'Naturalness and full production context/tool loads require separate review.'}


def save_report(directory, plan):
    value = report(plan, events(directory / 'results.jsonl'))
    temp = directory / f'.summary.{os.getpid()}.tmp'
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temp.replace(directory / 'summary.json')
    lines = ['# 上科大模型全天测试', '', f"状态：{value['status']}；覆盖率：{value['coverage']:.1%}",
             f"开始：{datetime.fromtimestamp(plan['started_at'], ZONE).isoformat()}",
             f"结束：{datetime.fromtimestamp(plan['ends_at'], ZONE).isoformat()}", '',
             '| 模型 | 已测/计划 | 正确率 | 17秒内可用率 | 请求成功率 | 成功P50/P95秒 | 超时 |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    def pct(v):
        return '—' if v is None else f'{v:.1%}'
    for model, row in value['models'].items():
        latency = '/'.join('—' if row[k] is None else f'{row[k]:.2f}' for k in ('successful_call_p50_seconds', 'successful_call_p95_seconds'))
        lines.append(f"| {model} | {row['trials']}/{row['planned_trials']} | {pct(row['task_pass_rate'])} | "
                     f"{pct(row['usable_at_17s_rate'])} | {pct(row['call_success_rate'])} | {latency} | {row['timeouts']} |")
    lines += ['', '按题型、小时及 token 用量的详细数据见 summary.json；虚构答案样本见 answers.jsonl。',
              '候选顺序仅供比较，不自动改模型。未完成、漏测或中断不能当成全天结论。',
              '延迟仅统计成功请求，须同时查看失败率。17秒按每次HTTP调用计算，工具两轮分别评估。',
              '检查仅覆盖指定客观任务；自然度、完整生产提示词和全部工具表现仍需另行评审。']
    temp = directory / f'.report.{os.getpid()}.tmp'
    temp.write_text('\n'.join(lines) + '\n')
    temp.replace(directory / 'report.md')
    return value


def make_plan(route, *, models=MODELS, rounds=48, interval=1800, timeout=45, now=None):
    start = time.time() if now is None else now
    return {'schema': 1, 'models': list(models), 'rounds': rounds, 'interval_seconds': interval,
            'timeout_seconds': timeout, 'fast_seconds': 17, 'gap_seconds': 2, 'max_output_tokens': 256,
            'started_at': start, 'ends_at': start + rounds * interval,
            'route_hashes': {m: model_usage.route_hash(route.primary_base_url, m) for m in models},
            'thinking_disabled': os.getenv('TEXT_MODEL_THINKING_DISABLED', 'false').lower() in {'1', 'true', 'yes'},
            'source_hash': hashlib.sha256(b''.join(Path(p).read_bytes() for p in (
                __file__, native_chat.__file__, model_client.__file__, model_client.openai_compat.__file__))
                + json.dumps(action_tools.TOOLS, sort_keys=True).encode()).hexdigest(),
            'max_http_calls': rounds * len(models) * (len(CASES) + 1),
            'long_context_chars': len(fixture('long_context', 0)[0][-1]['content'])}


async def run(directory, plan, route):
    path = directory / 'results.jsonl'
    # Repair only a torn final append before continuing the same journal.
    if path.exists():
        raw = path.read_bytes()
        if raw and not raw.endswith(b'\n'):
            path.write_bytes(raw[:raw.rfind(b'\n') + 1])
    reserved = {identity(r) for r in events(path)}
    for slot in range(plan['rounds']):
        start = plan['started_at'] + slot * plan['interval_seconds']
        end = min(start + plan['interval_seconds'], plan['ends_at'])
        if time.time() >= end:
            continue  # No catch-up bursts or shifting old samples into new hours.
        while time.time() < start:
            await asyncio.sleep(min(60, start - time.time()))
        for case, model in order(plan['models'], slot):
            if time.time() >= end:
                break
            key = (slot, case, model)
            if key in reserved:
                continue
            base = {'slot': slot, 'case': case, 'model': model, 'started_at': time.time()}
            append(path, {'event': 'started', **base})
            reserved.add(key)
            cfg = model_client.OpenAICompatibleTextConfig(route.primary_base_url, model, route.primary_api_key_env,
                timeout=plan['timeout_seconds'], max_output_tokens=plan['max_output_tokens'], usage_purpose='test_endpoint')
            result, answers = await trial(case, slot, cfg, fast_seconds=plan['fast_seconds'], deadline=end,
                                           gap_seconds=plan['gap_seconds'])
            append(path, {'event': 'result', **base, **result})
            append(directory / 'answers.jsonl', {**base, 'answers': answers})
            save_report(directory, plan)
            print(json.dumps({'slot': slot, 'model': model, 'case': case,
                              'passed': result['task_passed'], 'seconds': result['seconds']}), flush=True)
            await asyncio.sleep(min(plan['gap_seconds'], max(0, end - time.time())))
    while time.time() < plan['ends_at']:
        await asyncio.sleep(min(60, plan['ends_at'] - time.time()))
    save_report(directory, plan)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', help='Explicitly permit synthetic provider calls.')
    parser.add_argument('--report', action='store_true', help='Refresh report only, without provider calls.')
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--rounds', type=int, default=48)
    parser.add_argument('--interval-seconds', type=int, default=1800)
    parser.add_argument('--timeout-seconds', type=float, default=45)
    args = parser.parse_args(argv)
    if not 1 <= args.rounds <= 48 or args.interval_seconds < 1800 or not 0 < args.timeout_seconds <= 60:
        parser.error('Require 1..48 rounds, interval >=1800s and 0<timeout<=60s.')
    os.umask(0o077)
    directory = args.output_dir.resolve()
    if args.report:
        save_report(directory, json.loads((directory / 'manifest.json').read_text()))
        return 0
    config_utils.load_dotenv(ROOT / '.env')
    route = model_routing.load_model_routing_config()
    candidate = make_plan(route, rounds=args.rounds, interval=args.interval_seconds, timeout=args.timeout_seconds)
    if not args.live:
        print(json.dumps({**candidate, 'provider_calls': 0}, ensure_ascii=False, indent=2))
        return 0
    if not route.primary_base_url or not os.getenv(route.primary_api_key_env, '').strip():
        parser.error('Configured primary channel credentials are missing.')
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = directory / 'manifest.json'
        if manifest.exists():
            plan = json.loads(manifest.read_text())
            if any(plan[k] != candidate[k] for k in candidate if k not in {'started_at', 'ends_at'}):
                parser.error('Existing run configuration differs; use a new output directory.')
        else:
            plan = candidate
            manifest.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n')
        # Dedicated process: benchmark calls must not affect /stat or production billing.
        model_usage.configure(None)
        save_report(directory, plan)
        asyncio.run(run(directory, plan, route))
    return 0
